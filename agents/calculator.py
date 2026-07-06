import ast
import operator
import math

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
    "sqrt": math.sqrt,
    "log": math.log,
    "exp": math.exp,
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
        if isinstance(node, ast.Num):  # Python < 3.8
            return node.n
        elif isinstance(node, ast.Constant):  # Python >= 3.8
            if isinstance(node.value, (int, float)):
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

def run(state):
    query = state["input"]
    clean_query = query.lower()
    
    # Strip conversational prefix words
    for word in ["what is", "calculate", "solve", "math", "calculator", "equals", "equal to", "value of"]:
        clean_query = clean_query.replace(word, "")
    
    # Text operator mapping
    word_replacements = {
        "plus": "+",
        "minus": "-",
        "times": "*",
        "multiplied by": "*",
        "divided by": "/",
        "over": "/",
        "power": "**",
        "to the power of": "**",
    }
    for word, replacement in word_replacements.items():
        clean_query = clean_query.replace(word, replacement)
        
    allowed_chars = "0123456789+-*/%().^ "
    
    # Extract only valid characters or allowed math words
    expr_str = ""
    for char in clean_query:
        if char in allowed_chars or char.isalpha():
            expr_str += char
        else:
            expr_str += " "
            
    # Normalize spaces
    expr_str = " ".join(expr_str.split()).strip()
    
    if not expr_str:
        return {"output": "❌ I couldn't extract a mathematical expression from your request. Please try: 'calculate 25 * 4 + 10'."}
        
    try:
        # Replace '^' with exponent operator '**'
        eval_str = expr_str.replace("^", "**")
        result = safe_eval(eval_str)
        
        # Round floats if they are integers
        if isinstance(result, float) and result.is_integer():
            result = int(result)
            
        return {
            "output": f"🧮 Calculation Result:\n\n`{expr_str}` = **{result}**"
        }
    except Exception as e:
        return {
            "output": f"❌ Error evaluating expression '{expr_str}': {str(e)}"
        }
