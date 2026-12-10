# tycro
An interpreter for a (hybridly) typed superset of [micro](https://github.com/las-r/micro).

## Getting Started
```sh
pip install git+https://github.com/las-r/tycro
tycro <yourfile.tyc>
```

## Editor Support
There exists support for tycro in the following editors:
- [VSCode](https://github.com/las-r/tycro-vscode)

## Typing
Typing is optional but is not inferred. Any non-typed value is implicitly dynamically typed.

A type for a value is declaring following the name for it:
```tycro
name str = "tycro"
num int = 25
pi float = 3.14
```

To implicitly declare a dynamically typed value, use `any`:
```tycro
x any = 12345
x = 3.14
x = "i am a string now"

// no errors!
```

Arrays can be typed via `:T`:
```tycro
nums :int = [1, 2, 3, 4]
matrix ::int = [  // 2d array
    [1, 2, 3],
    [4, 5, 6],
    [7, 8, 9]
]
```

Both function returns function parameters can be typed:
```tycro
func add(x int, y int) int
    return x + y
end
```