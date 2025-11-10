# 1. Declaración de Variables
El traductor soporta la declaración y asignación de variables de tipos básicos: enteros, flotantes y cadenas de texto. En Python, los tipos de variables se determinan automáticamente, pero en C, deben especificarse explícitamente.
Tipos de variables: 
•	int: Números enteros.
•	float: Números de punto flotante.
•	char*: Cadenas de texto.

### Ejemplo de código Python
numero = 10
decimal = 3.14
texto = "Hola, mundo"

### Resultado código C 
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    int numero = 10;
    float decimal = 3.14;
    char* texto = "Hola, mundo";
    return 0;
}






# 2. Operadores
El traductor soporta los operadores básicos de Python, que incluyen operadores aritméticos, de comparación y lógicos. 
Operadores Aritméticos:
+  → Suma
-  → Resta
*  → Multiplicación
/  → División
Operadores de Comparación
==  → Igual a
!=  → Diferente de
<  → Menor que
<=  → Menor o igual que
>  → Mayor que
>=  → Mayor o igual que
Operadores Lógicos:
and → &&
or → ||
not → !
### Ejemplo de código Python
a = 10
b = 5
resultado = (a + b) * (a - b) / a
es_igual = a == b
es_menor = a < b and b > 0
### Resultado código C 
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    int a = 10;
    int b = 5;
    int resultado = (((a + b) * (a - b)) / a);
    int es_igual = (a == b);
    int es_menor = ((a < b) && (b > 0));
    return 0;
}

# 3. Estructuras de Control
El traductor soporta estructuras de control condicionales y bucles con traducción directa al equivalente en C.

3.1 Estructuras Condicionales
Las estructuras condicionales en Python (if, elif, else) se traducen directamente a if, else if, else en C.
### Ejemplo de código Python
x = 10
y = 20
if x < y:
    print("x es menor que y")
elif x == y:
    print("x es igual a y")
else:
    print("x es mayor que y")


### Resultado código C 
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    int x = 10;
    int y = 20;
    if ((x < y)) {
        printf("x es menor que y\n");;
    }
    else {
        if ((x == y)) {
            printf("x es igual a y\n");;
        }
        else {
            printf("x es mayor que y\n");;
        }
    }
    return 0;
}





3.2 Bucles
El traductor soporta tanto el bucle while como el bucle for. En Python, for se utiliza para iterar sobre secuencias o rangos, mientras que en C, se convierte en un bucle for clásico de iteración controlada.

Bucle for
### Ejemplo de código Python 
for i in range(5):
    print("Iteración:", i)
### Resultado código C 
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    for(int i = 0; i < 5; i++) {
        printf("Iteración: %d\n", i);;
    }
    return 0;
}



Bucle while
### Ejemplo de código Python 
contador = 5
while contador > 0:
    print(contador)
    contador -= 1
### Resultado código C 
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    int contador = 5;
    while ((contador > 0)) {
        printf("%d\n", contador);;
    }
    return 0;
}



# 4. Funciones
El traductor soporta la definición de funciones en Python y las traduce a funciones en C. La estructura general es la misma, aunque en C es necesario declarar el tipo de retorno de la función y los tipos de los parámetros.

### Ejemplo de código Python
def sumar(a, b):
    return a + b

resultado = sumar(10, 20)
print("La suma es:", resultado)

### Resultado código C 
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int sumar(int a, int b) {
    return (a + b);
}

int main() {
    int resultado = sumar(10, 20);
    printf("La suma es: %d\n", resultado);;
    return 0;
}

# 5. Entrada y Salida
El traductor soporta la función input() de Python, que se traduce a fgets() en C para capturar entradas desde la consola. La salida estándar print() de Python se convierte en printf() en C.

### Ejemplo de código Python
nombre = input("Introduce tu nombre: ")
print("Hola,", nombre)

### Resultado código C 
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    char input_str[100];
    printf("Introduce tu nombre: ");
    fgets(input_str, sizeof(input_str), stdin);
    char* nombre = input_str;
    printf("Hola, %s\n", nombre);;
    return 0;
}
