from copy import deepcopy
import operator as op
import os

# tycro nodes
# by las-r

# constants
UNOPS = {
    "-": op.neg, "~": op.inv,
    "!": lambda a: int(a == 0)
}
BINOPS = {
    "+": op.add, "-": op.sub, "*": op.mul, "/": op.truediv,
    "%": op.mod, "&": op.and_, "|": op.or_, "^": op.xor,
    "==": lambda a, b: int(a == b),
    "!=": lambda a, b: int(a != b),
    ">=": lambda a, b: int(a >= b),
    "<=": lambda a, b: int(a <= b),
    ">": lambda a, b: int(a > b),
    "<": lambda a, b: int(a < b),
}
TYPES = {"arr": list, "float": float, "int": int, "str": str}
TYPENAMES = {v: k for k, v in TYPES.items()}

# type class
class Type:
    def __init__(self, base, depth=0):
        self.base = base
        self.depth = depth

    def __str__(self):
        return (":" * self.depth) + self.base

# helpers
def checkt(val, expected):
    if expected is None or expected.base == "any":
        return
    if expected.depth > 0:
        if not isinstance(val, list):
            raise TypeError(f"Expected {expected}, got {TYPENAMES.get(type(val), type(val).__name__)}")
        t = Type(expected.base, expected.depth - 1)
        for item in val:
            checkt(item, t)
    else:
        if expected.base == "func":
            if not (isinstance(val, Function) or callable(val)):
                raise TypeError(f"Expected func, got {type(val).__name__}")
        else:
            py_type = TYPES.get(expected.base)
            if isinstance(val, bool) or not isinstance(val, py_type):
                raise TypeError(f"Expected {expected}, got {TYPENAMES.get(type(val), type(val).__name__)}")

# exceptions
class Break(Exception):
    pass

class Return(Exception):
    def __init__(self, value):
        self.value = value

# function object
class Function:
    def __init__(self, params, body, env, rtype=None):
        self.params = params
        self.body = body
        self.env = env
        self.rtype = rtype
        
# literal node
class LiteralNode:
    def __init__(self, value):
        self.value = value
    
    def eval(self, env, paths=None):
        return self.value

# variable nodes
class VariableNode:
    def __init__(self, name):
        self.name = name
    
    def eval(self, env, paths=None):
        if self.name in env:
            return env[self.name]
        raise Exception(f"Undefined variable: {self.name}")

class AssignNode:
    def __init__(self, name, expr, vtype=None):
        self.name = name
        self.expr = expr
        self.vtype = vtype

    def eval(self, env, paths=None):
        types = env.setdefault("__types__", {})
        val = self.expr.eval(env)
        if isinstance(val, list):
            val = val.copy()
        if self.vtype is not None:
            if self.name in types and str(types[self.name]) != str(self.vtype):
                raise TypeError(f"Cannot redeclare '{self.name}' as '{self.vtype}', already '{types[self.name]}'")
            checkt(val, self.vtype)
            types[self.name] = self.vtype
        elif self.name in types:
            checkt(val, types[self.name])
        env[self.name] = val

    
# operation nodes
class UnaryOpNode:
    def __init__(self, op, a):
        self.op = op
        self.a = a
    
    def eval(self, env, paths=None):
        a = self.a.eval(env)
        if self.op in UNOPS:
            return UNOPS[self.op](a)
        raise Exception(f"Unknown unary operator: {self.op}")
    
class BinaryOpNode:
    def __init__(self, a, op, b):
        self.a = a
        self.op = op
        self.b = b
    
    def eval(self, env, paths=None):
        a = self.a.eval(env)
        if self.op == "&&": return int(a != 0 and self.b.eval(env) != 0)
        if self.op == "||": return int(a != 0 or self.b.eval(env) != 0)
        b = self.b.eval(env)
        if self.op in BINOPS:
            return BINOPS[self.op](a, b)
        raise Exception(f"Unknown binary operator: {self.op}")
    
# array nodes
class ArrayNode:
    def __init__(self, items):
        self.items = items
        
    def eval(self, env, paths=None):
        return [i.eval(env) for i in self.items]
    
class IndexNode:
    def __init__(self, arr, idx):
        self.arr = arr
        self.idx = idx
        
    def eval(self, env, paths=None):
        arr = self.arr.eval(env)
        idx = self.idx.eval(env)
        return arr[idx]
    
class IndexAssignNode:
    def __init__(self, arr, idx, val):
        self.arr = arr
        self.idx = idx
        self.val = val

    def eval(self, env, paths=None):
        arr = self.arr.eval(env)
        idx = self.idx.eval(env)
        val = self.val.eval(env)
        target, depth = self.arr, 1
        while isinstance(target, IndexNode):
            target = target.arr
            depth += 1
        if isinstance(target, VariableNode):
            vtype = env.get("__types__", {}).get(target.name)
            if vtype is not None and vtype.depth >= depth:
                checkt(val, Type(vtype.base, vtype.depth - depth))
        arr[idx] = val
    
# control flow nodes
class IfNode:
    def __init__(self, cond, body, ebody):
        self.cond = cond
        self.body = body
        self.ebody = ebody
        
    def eval(self, env, paths=None):
        if self.cond.eval(env) != 0:
            for node in self.body:
                node.eval(env, paths)
        else:
            for node in self.ebody:
                node.eval(env, paths)
                
class WhileNode:
    def __init__(self, cond, body):
            self.cond = cond
            self.body = body
            
    def eval(self, env, paths=None):
        try:
            while self.cond.eval(env) != 0:
                for node in self.body:
                    node.eval(env, paths)
        except Break:
            pass
        
class BreakNode:
    def __init__(self):
        pass
    
    def eval(self, env, paths=None):
        raise Break
    
# function nodes
class FunctionNode:
    def __init__(self, name, params, body, rtype=None):
        self.name = name
        self.params = params
        self.body = body
        self.rtype = rtype

    def eval(self, env, paths=None):
        env[self.name] = Function(self.params, self.body, env, self.rtype)
        
class CallNode:
    def __init__(self, name, args):
        self.name, self.args = name, args

    def eval(self, env, paths=None):
        if self.name not in env:
            raise Exception(f"Undefined function: {self.name}")
        func = env[self.name]
        copy = lambda v: deepcopy(v) if isinstance(v, list) else v
        eargs = [a.eval(env) for a in self.args]
        if callable(func):
            return func(*[copy(a) for a in eargs])
        if isinstance(func, Function):
            if len(self.args) != len(func.params):
                raise Exception(f"Argument mismatch for {self.name}")
            outer_types = func.env.get("__types__", {})
            lenv = {k: copy(v) for k, v in func.env.items() if k != "__types__"}
            lenv["__types__"] = outer_types.copy()
            for (pname, ptype), arg_val in zip(func.params, eargs):
                val = copy(arg_val)
                checkt(val, ptype)
                lenv[pname] = val
                if ptype is not None:
                    lenv["__types__"][pname] = ptype
                else:
                    lenv["__types__"].pop(pname, None)
            try:
                for node in func.body:
                    node.eval(lenv)
            except Return as e:
                checkt(e.value, func.rtype)
                return e.value
            checkt(None, func.rtype)
            return

        raise Exception(f"'{self.name}' is not a callable function")
    
class ReturnNode:
    def __init__(self, expr):
        self.expr = expr
        
    def eval(self, env, paths=None):
        raise Return(self.expr.eval(env) if self.expr else None)
    
# import nodes
class ImportNode:
    def __init__(self, path):
        self.path = path

    def eval(self, env, paths):
        from . import lexer
        from . import parser
        fpath = os.path.abspath(
            os.path.join(os.path.dirname(paths[-1]), self.path.eval(env))
        )
        if fpath in paths:
            raise Exception(f"Circular import: {fpath}")
        paths.append(fpath)
        with open(fpath) as f:
            code = f.read()
        tokens = lexer.tokenize(code)
        nodes = parser.parse(tokens)
        for node in nodes:
            node.eval(env, paths)
        paths.pop()