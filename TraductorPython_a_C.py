import ast
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

class PythonToCTranslator(ast.NodeVisitor):
    def __init__(self):
        self.c_code = ""
        self.indent_level = 0
        self.variables = {}
        self.functions = {}
        self.classes = {}
        self.imports = set()
        self.needs_time = False

    def indent(self):
        return "    " * self.indent_level

    def visit_Module(self, node):
        for stmt in node.body:
            if isinstance(stmt, ast.Import):
                self.visit(stmt)
            elif isinstance(stmt, ast.ImportFrom):
                self.visit(stmt)

        includes = set()
        if 'datetime' in self.imports:
            includes.add("#include <time.h>")
        includes.update({
            "#include <stdio.h>",
            "#include <stdlib.h>",
            "#include <string.h>"
        })
        for inc in sorted(includes):
            self.c_code += f"{inc}\n"
        self.c_code += "\n"

        class_defs = [n for n in node.body if isinstance(n, ast.ClassDef)]
        function_defs = [n for n in node.body if isinstance(n, ast.FunctionDef)]
        other_statements = [n for n in node.body if not isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.Import, ast.ImportFrom))]

        for class_def in class_defs:
            self.visit(class_def)
            self.c_code += "\n"

        for func in function_defs:
            self.visit(func)
            self.c_code += "\n"

        self.c_code += "int main() {\n"
        self.indent_level += 1
        for stmt in other_statements:
            self.visit(stmt)
        self.c_code += f"{self.indent()}return 0;\n"
        self.indent_level -= 1
        self.c_code += "}\n"

    def visit_Import(self, node):
        for alias in node.names:
            module_name = alias.name
            self.imports.add(module_name)
            if module_name == "datetime":
                self.needs_time = True

    def visit_ImportFrom(self, node):
        module_name = node.module
        self.imports.add(module_name)
        if module_name == "datetime":
            self.needs_time = True

    def visit_ClassDef(self, node):
        class_name = node.name
        self.c_code += f'typedef struct {class_name} {{\n'
        for stmt in node.body:
            if isinstance(stmt, ast.FunctionDef):
                func_name = stmt.name
                self.c_code += f'    void (*{func_name})(struct {class_name}*, int, int);\n'
            elif isinstance(stmt, ast.Assign):
                var_type = self.infer_type(stmt.value)
                var_name = stmt.targets[0].id
                self.c_code += f'    {var_type} {var_name};\n'
        self.c_code += f'}} {class_name};\n\n'
        for stmt in node.body:
            if isinstance(stmt, ast.FunctionDef):
                self.visit(stmt)

    def visit_FunctionDef(self, node):
        func_name = node.name
        args = [arg.arg for arg in node.args.args]
        if args and args[0] in self.classes:
            class_name = args[0]
            args_str = f'struct {class_name}* self'
            if len(args) > 1:
                args_str += ", " + ", ".join([f"int {arg}" for arg in args])
            return_type = "void"
        else:
            args_str = ", ".join([f"int {arg}" for arg in args])
            return_type = "int"
        self.c_code += f"{return_type} {func_name}({args_str}) {{\n"
        self.indent_level += 1
        for stmt in node.body:
            self.visit(stmt)
        self.indent_level -= 1
        self.c_code += f"{self.indent()}}}\n"

    def visit_Assign(self, node):
        target = node.targets[0]
        if isinstance(target, ast.Name):
            var_name = target.id
            value = self.visit(node.value)
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                value = f'"{value}"'
            if var_name not in self.variables:
                var_type = self.infer_type(node.value)
                self.variables[var_name] = var_type
                self.c_code += f"{self.indent()}{var_type} {var_name} = {value};\n"
            else:
                self.c_code += f"{self.indent()}{var_name} = {value};\n"
        elif isinstance(target, ast.Attribute):
            var_name = target.attr
            value = self.visit(node.value)
            self.c_code += f"{self.indent()}self->{var_name} = {value};\n"
        else:
            self.generic_visit(node)

    def visit_BoolOp(self, node):
        op = '&&' if isinstance(node.op, ast.And) else '||'
        values = [self.visit(v) for v in node.values]
        return f"({f' {op} '.join(values)})"

    def infer_type(self, node):
        if isinstance(node, ast.Num):
            if isinstance(node.n, int):
                return "int"
            elif isinstance(node.n, float):
                return "float"
            else:
                return "double"
        elif isinstance(node, ast.Str):
            return "char*"
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, int):
                return "int"
            elif isinstance(node.value, float):
                return "float"
            elif isinstance(node.value, str):
                return "char*"
            elif node.value is None:
                return "int"
            else:
                return "int"
        elif isinstance(node, ast.NameConstant):
            if node.value is None:
                return "int" 
            elif node.value is True:
                return "int"
            elif node.value is False:
                return "int"
            else:
                return "int"
        elif isinstance(node, ast.List):
            return "int*" 
        elif isinstance(node, ast.Dict):
            return "struct Dict*" 
        elif isinstance(node, ast.Name):
            var_name = node.id
            return self.variables.get(var_name, "int")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
                if func_name == "input":
                    return "char*"
                elif func_name == "int":
                    return "int"
                elif func_name == "float":
                    return "float"
            return "int" 
        elif isinstance(node, ast.BinOp):
            left_type = self.infer_type(node.left)
            right_type = self.infer_type(node.right)
            if left_type == "float" or right_type == "float":
                return "float"
            else:
                return "int"
        else:
            return "int"

    def visit_Expr(self, node):
        expr = self.visit(node.value)
        self.c_code += f"{self.indent()}{expr};\n"

    def extract_binop_operands(self, node):
        operands = []
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            operands += self.extract_binop_operands(node.left)
            operands += self.extract_binop_operands(node.right)
        else:
            operands.append(node)
        return operands

    def visit_Call(self, node):
        func_name = ""
        if isinstance(node.func, ast.Attribute):
            func_name = node.func.attr
            if func_name == "now":
                self.needs_time = True
                return self.handle_datetime_now()
        elif isinstance(node.func, ast.Name):
            func_name = node.func.id

        if func_name == "print":
            if len(node.args) == 0:
                return 'printf("\\n");'

            if len(node.args) == 1 and isinstance(node.args[0], ast.BinOp):
                binop = node.args[0]
                operands = self.extract_binop_operands(binop)

                format_str = ""
                c_args = []
                for operand in operands:
                    if isinstance(operand, ast.Constant):
                        if isinstance(operand.value, str):
                            format_str += operand.value
                        elif isinstance(operand.value, int):
                            format_str += "%d"
                            c_args.append(str(operand.value))
                        elif isinstance(operand.value, float):
                            format_str += "%f"
                            c_args.append(str(operand.value))
                        else:
                            format_str += "%d"
                            c_args.append(str(operand.value))
                    elif isinstance(operand, ast.Str):
                        format_str += operand.s
                    elif isinstance(operand, ast.Name):
                        var_name = operand.id
                        var_type = self.variables.get(var_name, "int")
                        if var_type == "int":
                            format_str += "%d"
                            c_args.append(var_name)
                        elif var_type in ["float", "double"]:
                            format_str += "%f"
                            c_args.append(var_name)
                        elif var_type == "char*":
                            format_str += "%s"
                            c_args.append(var_name)
                        else:
                            format_str += "%s"  
                            c_args.append(var_name)
                    elif isinstance(operand, ast.BinOp):
                        expr = self.visit(operand)
                        expr_type = self.infer_type(operand)
                        if expr_type == "int":
                            format_str += "%d"
                        elif expr_type == "float":
                            format_str += "%f"
                        c_args.append(expr)
                    else:
                        format_str += "%d"
                        c_args.append(self.visit(operand))

                format_str += "\\n"
                if c_args:
                    c_args_str = ", ".join(c_args)
                    return f'printf("{format_str}", {c_args_str});'
                else:
                    return f'printf("{format_str}");'

            format_str = ""
            c_args = []
            for arg in node.args:
                if isinstance(arg, ast.JoinedStr):
                    fs_format, fs_args = self.handle_fstring(arg)
                    format_str += fs_format
                    c_args.extend(fs_args)
                elif isinstance(arg, ast.Constant):
                    if isinstance(arg.value, str):
                        format_str += arg.value + " "
                    elif isinstance(arg.value, int):
                        format_str += "%d "
                        c_args.append(str(arg.value))
                    elif isinstance(arg.value, float):
                        format_str += "%f "
                        c_args.append(str(arg.value))
                    else:
                        format_str += "%d "
                        c_args.append(str(arg.value))
                elif isinstance(arg, ast.Str):
                    format_str += arg.s + " "
                elif isinstance(arg, ast.Num):
                    if isinstance(arg.n, int):
                        format_str += "%d "
                        c_args.append(str(arg.n))
                    elif isinstance(arg.n, float):
                        format_str += "%f "
                        c_args.append(str(arg.n))
                elif isinstance(arg, ast.Name):
                    var_name = arg.id
                    var_type = self.variables.get(var_name, "int")
                    if var_type == "int":
                        format_str += "%d "
                        c_args.append(var_name)
                    elif var_type in ["float", "double"]:
                        format_str += "%f "
                        c_args.append(var_name)
                    elif var_type == "char*":
                        format_str += "%s "
                        c_args.append(var_name)
                    else:
                        format_str += "%s "
                        c_args.append(var_name)
                elif isinstance(arg, ast.BinOp):
                    expr = self.visit(arg)
                    expr_type = self.infer_type(arg)
                    if expr_type == "int":
                        format_str += "%d "
                    elif expr_type == "float":
                        format_str += "%f "
                    c_args.append(expr)
                else:
                    format_str += "%d "
                    c_args.append(self.visit(arg))

            format_str = format_str.strip() + "\\n"
            if c_args:
                c_args_str = ", ".join(c_args)
                return f'printf("{format_str}", {c_args_str});'
            else:
                return f'printf("{format_str}");'
        elif func_name == "input":
            prompt = ""
            var_name = ""
            if node.args:
                if isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    prompt = node.args[0].value
                elif isinstance(node.args[0], ast.Str):
                    prompt = node.args[0].s
            temp_var = "input_str"
            self.c_code += f"{self.indent()}char {temp_var}[100];\n"
            if prompt:
                self.c_code += f'{self.indent()}printf("{prompt}");\n'
            self.c_code += f'{self.indent()}fgets({temp_var}, sizeof({temp_var}), stdin);\n'
            return temp_var
        elif func_name == "int":
            if node.args:
                arg = node.args[0]
                input_var = self.visit(arg)
                return f'atoi({input_var})'
            else:
                return "0"  
        else:
            args_str = ", ".join([self.visit(arg) for arg in node.args])
            return f"{func_name}({args_str})"

    def handle_fstring(self, node):
        """
        Convierte un ast.JoinedStr (f-string) en una cadena de formato C y una lista de argumentos.
        """
        format_str = ""
        c_args = []
        for value in node.values:
            if isinstance(value, ast.Str):
                format_str += value.s
            elif isinstance(value, ast.FormattedValue):
                expr = value.value
                expr_code = self.visit(expr)
                expr_type = self.infer_type(expr)
                if expr_type == "int":
                    format_str += "%d"
                elif expr_type == "float":
                    format_str += "%f"
                elif expr_type == "char*":
                    format_str += "%s"
                else:
                    format_str += "%s"
                c_args.append(expr_code)
        format_str += "\\n"
        if c_args:
            return f'{format_str}', c_args
        else:
            return f'{format_str}', []

    def handle_datetime_now(self):
        """
        Traduce datetime.now().year a código C utilizando time.h
        """
        code = (
            f"{self.indent()}time_t t = time(NULL);\n"
            f"{self.indent()}struct tm *tm_info = localtime(&t);\n"
            f"{self.indent()}int anio_actual = tm_info->tm_year + 1900;\n"
        )
        self.c_code += code
        return "anio_actual"

    def visit_NameConstant(self, node):
        if node.value is None:
            return "0" 
        elif node.value is True:
            return "1"
        elif node.value is False:
            return "0"
        else:
            return "0" 

    def infer_type(self, node):
        if isinstance(node, ast.Num):
            if isinstance(node.n, int):
                return "int"
            elif isinstance(node.n, float):
                return "float"
            else:
                return "double"
        elif isinstance(node, ast.Str):
            return "char*"
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, int):
                return "int"
            elif isinstance(node.value, float):
                return "float"
            elif isinstance(node.value, str):
                return "char*"
            elif node.value is None:
                return "int" 
            else:
                return "int"
        elif isinstance(node, ast.NameConstant):
            if node.value is None:
                return "int" 
            elif node.value is True:
                return "int"
            elif node.value is False:
                return "int"
            else:
                return "int"
        elif isinstance(node, ast.List):
            return "int*"  
        elif isinstance(node, ast.Dict):
            return "struct Dict*"  
        elif isinstance(node, ast.Name):
            var_name = node.id
            return self.variables.get(var_name, "int")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
                if func_name == "input":
                    return "char*"
                elif func_name == "int":
                    return "int"
                elif func_name == "float":
                    return "float"
            return "int"
        elif isinstance(node, ast.BinOp):
            left_type = self.infer_type(node.left)
            right_type = self.infer_type(node.right)
            if left_type == "float" or right_type == "float":
                return "float"
            else:
                return "int"
        else:
            return "int" 

    def visit_If(self, node):
        test = self.visit(node.test)
        self.c_code += f"{self.indent()}if ({test}) {{\n"
        self.indent_level += 1
        for stmt in node.body:
            self.visit(stmt)
        self.indent_level -= 1
        self.c_code += f"{self.indent()}}}\n"
        if node.orelse:
            self.c_code += f"{self.indent()}else {{\n"
            self.indent_level += 1
            for stmt in node.orelse:
                self.visit(stmt)
            self.indent_level -= 1
            self.c_code += f"{self.indent()}}}\n"

    def visit_While(self, node):
        test = self.visit(node.test)
        self.c_code += f"{self.indent()}while ({test}) {{\n"
        self.indent_level += 1
        for stmt in node.body:
            self.visit(stmt)
        self.indent_level -= 1
        self.c_code += f"{self.indent()}}}\n"

    def visit_For(self, node):
        if isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name) and node.iter.func.id == "range":
            args = node.iter.args
            var = node.target.id
            if len(args) == 1:
                start = "0"
                end = self.visit(args[0])
                self.variables[var] = "int"
                self.c_code += f"{self.indent()}for(int {var} = {start}; {var} < {end}; {var}++) {{\n"
            elif len(args) == 2:
                start = self.visit(args[0])
                end = self.visit(args[1])
                self.variables[var] = "int"
                self.c_code += f"{self.indent()}for(int {var} = {start}; {var} < {end}; {var}++) {{\n"
            else:
                self.generic_visit(node)
                return
            self.indent_level += 1
            for stmt in node.body:
                self.visit(stmt)
            self.indent_level -= 1
            self.c_code += f"{self.indent()}}}\n"
        else:
            self.generic_visit(node)

    def visit_BinOp(self, node):
        left = self.visit(node.left)
        op = self.visit(node.op)
        right = self.visit(node.right)
        return f"({left} {op} {right})"

    def visit_Add(self, node):
        return "+"

    def visit_Sub(self, node):
        return "-"

    def visit_Mult(self, node):
        return "*"

    def visit_Div(self, node):
        return "/"

    def visit_Num(self, node):
        return str(node.n)

    def visit_Str(self, node):
        return node.s 

    def visit_Constant(self, node):
        if isinstance(node.value, str):
            return node.value 
        elif isinstance(node.value, (int, float)):
            return str(node.value)
        elif node.value is None:
            return "0" 
        else:
            return "0" 

    def visit_Name(self, node):
        return node.id

    def visit_Compare(self, node):
        left = self.visit(node.left)
        comparator = self.visit(node.ops[0])
        right = self.visit(node.comparators[0])
        return f"({left} {comparator} {right})"

    def visit_Eq(self, node):
        return "=="

    def visit_NotEq(self, node):
        return "!="

    def visit_Lt(self, node):
        return "<"

    def visit_LtE(self, node):
        return "<="

    def visit_Gt(self, node):
        return ">"

    def visit_GtE(self, node):
        return ">="

    def visit_Return(self, node):
        value = self.visit(node.value)
        self.c_code += f"{self.indent()}return {value};\n"

    def visit_List(self, node):
        elements = [self.visit(element) for element in node.elts]
        return "{" + ", ".join(elements) + "}"

    def visit_Dict(self, node):
        return "/* Diccionario no soportado */"

    def generic_visit(self, node):
        print(f"Node type {type(node).__name__} no implementado")
        pass

def translate_python_to_c(python_code):
    try:
        tree = ast.parse(python_code)
    except SyntaxError as e:
        messagebox.showerror("Error de Sintaxis", f"Error de sintaxis en el código Python:\n{e}")
        return ""
    translator = PythonToCTranslator()
    translator.visit(tree)
    return translator.c_code

class TranslatorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Traductor de Python a C Brayan Valera 1-20-2488")
        self.root.geometry("1200x800")
        
        self.create_widgets()

    def create_widgets(self):
        python_frame = tk.Frame(self.root)
        python_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        python_label = tk.Label(python_frame, text="Código Python", font=("Arial", 14))
        python_label.pack()

        self.python_text = scrolledtext.ScrolledText(python_frame, wrap=tk.NONE, font=("Consolas", 12))
        self.python_text.pack(fill=tk.BOTH, expand=True)

        button_frame = tk.Frame(self.root)
        button_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        translate_button = tk.Button(button_frame, text="Traducir a C", command=self.translate_code, bg="#4CAF50", fg="white")
        translate_button.pack(side=tk.LEFT, padx=5)

        save_button = tk.Button(button_frame, text="Guardar Código C", command=self.save_c_code, bg="#2196F3", fg="white")
        save_button.pack(side=tk.LEFT, padx=5)

        load_button = tk.Button(button_frame, text="Cargar Código Python", command=self.load_python_code, bg="#f44336", fg="white")
        load_button.pack(side=tk.LEFT, padx=5)

        clear_button = tk.Button(button_frame, text="Limpiar", command=self.clear_text, bg="#555555", fg="white")
        clear_button.pack(side=tk.LEFT, padx=5)

        c_frame = tk.Frame(self.root)
        c_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        c_label = tk.Label(c_frame, text="Código C Generado", font=("Arial", 14))
        c_label.pack()

        self.c_text = scrolledtext.ScrolledText(c_frame, wrap=tk.NONE, font=("Consolas", 12), state=tk.DISABLED)
        self.c_text.pack(fill=tk.BOTH, expand=True)

    def translate_code(self):
        python_code = self.python_text.get("1.0", tk.END)
        if not python_code.strip():
            messagebox.showwarning("Advertencia", "Por favor, ingresa el código Python a traducir.")
            return
        c_code = translate_python_to_c(python_code)
        if c_code:
            self.c_text.config(state=tk.NORMAL)
            self.c_text.delete("1.0", tk.END)
            self.c_text.insert(tk.END, c_code)
            self.c_text.config(state=tk.DISABLED)
            messagebox.showinfo("Éxito", "Traducción completada exitosamente.")

    def save_c_code(self):
        c_code = self.c_text.get("1.0", tk.END)
        if not c_code.strip():
            messagebox.showwarning("Advertencia", "No hay código C para guardar.")
            return
        file_path = filedialog.asksaveasfilename(defaultextension=".c",
                                                 filetypes=[("Archivos C", "*.c"), ("Todos los archivos", "*.*")],
                                                 title="Guardar Código C")
        if file_path:
            try:
                with open(file_path, "w") as file:
                    file.write(c_code)
                messagebox.showinfo("Éxito", f"Código C guardado en {file_path}.")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar el archivo:\n{e}")

    def load_python_code(self):
        file_path = filedialog.askopenfilename(defaultextension=".py",
                                               filetypes=[("Archivos Python", "*.py"), ("Todos los archivos", "*.*")],
                                               title="Cargar Código Python")
        if file_path:
            try:
                with open(file_path, "r") as file:
                    python_code = file.read()
                self.python_text.delete("1.0", tk.END)
                self.python_text.insert(tk.END, python_code)
                messagebox.showinfo("Éxito", f"Código Python cargado desde {file_path}.")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo cargar el archivo:\n{e}")

    def clear_text(self):
        self.python_text.delete("1.0", tk.END)
        self.c_text.config(state=tk.NORMAL)
        self.c_text.delete("1.0", tk.END)
        self.c_text.config(state=tk.DISABLED)

def main():
    root = tk.Tk()
    app = TranslatorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()