from operator import add, sub, mul, floordiv
from brewparse import parse_program
from intbase import InterpreterBase, ErrorType

class Interpreter(InterpreterBase):
    MATH_OPERATION = {
        "+": add,
        "-": sub,
        "*": mul,
        "/": floordiv
    }

    def __init__(self, console_output=True, inp=None, trace_output=False):
        super().__init__(console_output, inp)
        self.variables = {}

    def run(self, program):
        # RESET STATE
        self.variables = {}

        # Parse source program
        ast = parse_program("[func main [] [+ 5 6]]")

        # Inspect program node
        # Print is for debugging purposes
        print(ast.get("functions"))
        functions = ast.get("functions")

        # Verify there is the only function
        if len(functions) != 1 :
            super().error(ErrorType.NAME_ERROR, "more than one function or no function defined in body")
            
        main_func_node = functions[0]

        # Verify it is main function
        if main_func_node.get("name") != "main":
            super().error(ErrorType.NAME_ERROR, "main function not found")

        body_node = main_func_node.get("body")
        self.eval_expr(body_node)


    def eval_expr(self, expr):
        if expr.elem_type == InterpreterBase.INT_NODE:
            return expr.get("val")
        if expr.elem_type == InterpreterBase.FCALL_NODE:
            return self.eval_func(expr)
        return

    def eval_func(self, func):
        func_name = func.get("fn").get("name")

        match func_name:
            case "print":
                return
            case "+" | "-" | "*" | "/":
                num = func.get("args")
                num1 = self.eval_expr(num[0])
                num2 = self.eval_expr(num[1])
                return self.MATH_OPERATION[func_name](num1, num2)
            case _:
                super().error(ErrorType.NAME_ERROR, "function not supported")