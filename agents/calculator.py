import ast
import operator
import math
import re
from utils.llm import llm

# Supported safe operators
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

# Supported safe math functions and constants
FUNCTIONS = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "factorial": math.factorial,
    "floor": math.floor,
    "ceil": math.ceil,
    "radians": math.radians,
    "degrees": math.degrees,
    "abs": abs,
    "min": min,
    "max": max,
    "round": round,
    "pow": math.pow,
    "pi": math.pi,
    "e": math.e,
}

def safe_eval(expr_str: str):
    """Parses and evaluates a mathematical string safely using AST."""
    expr_str = expr_str.replace(" ", "")
    try:
        tree = ast.parse(expr_str, mode="eval")
    except SyntaxError:
        raise ValueError("Invalid math syntax")

    def _eval(node):
        # Compatibility check for Python < 3.8 vs Python >= 3.8/3.14+
        if hasattr(ast, "Num") and isinstance(node, getattr(ast, "Num")):
            return node.n
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                return node.value
            raise ValueError("Only numeric constants allowed")
        elif isinstance(node, ast.BinOp):
            left = _eval(node.left)
            right = _eval(node.right)
            op_type = type(node.op)
            if op_type in OPERATORS:
                return OPERATORS[op_type](left, right)
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        elif isinstance(node, ast.UnaryOp):
            operand = _eval(node.operand)
            op_type = type(node.op)
            if op_type in OPERATORS:
                return OPERATORS[op_type](operand)
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        elif isinstance(node, ast.Name):
            if node.id in FUNCTIONS:
                return FUNCTIONS[node.id]
            raise ValueError(f"Unsupported name: {node.id}")
        elif isinstance(node, ast.Call):
            func = _eval(node.func)
            if not callable(func):
                raise ValueError("Called object is not a function")
            args = [_eval(arg) for arg in node.args]
            return func(*args)
        else:
            raise ValueError(f"Unsupported node: {type(node).__name__}")

    return _eval(tree.body)

def clean_expression(query: str) -> str:
    """Cleans conversational natural language into an evaluable math string."""
    clean = query.lower().strip()

    # Conversational prefixes/suffixes
    phrases = [
        "what is the value of", "what is the square root of", "square root of", "sqrt of",
        "what is", "what's", "calculate", "solve", "math", "calculator", "equals", "equal to",
        "value of", "how much is", "evaluate", "compute", "find", "can you calculate",
        "please calculate", "give me"
    ]
    
    # Specific math phrase replacements
    replacements = [
        ("square root of", "sqrt"),
        ("sqrt of", "sqrt"),
        ("factorial of", "factorial"),
        ("multiplied by", "*"),
        ("divided by", "/"),
        ("to the power of", "**"),
        ("power of", "**"),
        ("power", "**"),
        ("times", "*"),
        ("into", "*"),
        ("plus", "+"),
        ("minus", "-"),
        ("over", "/"),
        ("modulo", "%"),
        ("mod", "%"),
        ("^", "**"),
    ]

    for old, new in replacements:
        clean = clean.replace(old, new)

    for phrase in phrases:
        clean = clean.replace(phrase, " ")

    # Handle factorial format like 5! -> factorial(5)
    clean = re.sub(r'(\d+)\s*!', r'factorial(\1)', clean)

    # Tokenize words to filter out non-math words while retaining numbers, symbols, and allowed math functions
    tokens = re.findall(r'[a-zA-Z]+|\d+\.\d+|\d+|[+\-*/%().^]', clean)
    filtered_tokens = []
    for token in tokens:
        if token.isalpha():
            if token in FUNCTIONS:
                filtered_tokens.append(token)
        else:
            filtered_tokens.append(token)

    expr_str = "".join(filtered_tokens).strip()
    return expr_str

def run(state):
    query = state["input"]
    clean_query = query.lower().strip()
    
    # Intercept request to launch the Windows Calculator app directly
    if any(w in clean_query for w in ["open calculator", "launch calculator", "start calculator", "open calc", "run calculator"]):
        try:
            import subprocess
            subprocess.Popen("calc.exe")
            return {"output": "🧮 Opening Windows Calculator application..."}
        except Exception as e:
            return {"output": f"❌ Calculator failed to launch: {e}"}
            
    expr_str = clean_expression(query)
    
    if expr_str:
        try:
            eval_str = expr_str.replace("^", "**")
            result = safe_eval(eval_str)
            
            # Format float if integer
            if isinstance(result, float) and result.is_integer():
                result = int(result)
                
            return {
                "output": f"🧮 Calculation Result:\n\n`{expr_str}` = **{result}**"
            }
        except Exception as eval_err:
            print(f"[Safe Eval Failed for '{expr_str}']: {eval_err}")

    # Fallback to LLM for word problems or complex mathematical expressions
    try:
        prompt = f"You are a mathematical calculator assistant. Solve the following query concisely with final numerical result:\n{query}"
        llm_response = llm.invoke(prompt)
        res_text = str(llm_response).strip()
        if res_text:
            return {"output": f"🧮 Calculation Result:\n\n{res_text}"}
    except Exception as llm_err:
        print(f"[LLM Math Fallback Error]: {llm_err}")

    return {"output": "❌ Could not evaluate expression. Please try: 'calculate 25 * 4 + 10' or 'sqrt(144)'."}

