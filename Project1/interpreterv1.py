from brewparse import parse_program
from intbase import InterpreterBase, ErrorType

class Interpreter(InterpreterBase):
    def __init__(self, console_output=True, inp=None, trace_output=False):
        super().__init__(console_output, inp)

    def run(self, program):
        # RESET STATE

        # Parse source program
        ast = parse_program(program)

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
        return