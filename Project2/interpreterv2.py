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
        self.functions = {}

    def run(self, program):
        # Reset state
        self.functions = {}
        self.variable_stack = []

        # Parse source program
        ast = parse_program(program)

        # Inspect program node
        # Print is for debugging purposes
        print(ast.get("functions"))
        functions = ast.get("functions")

        # Load all functions
        main_func_node = None
        for func in functions:
            func_name = func.get("name")

            # Check if it's the main function
            if func_name == "main":
                # Check it's not a duplicate
                if main_func_node is not None:
                    super().error(ErrorType.NAME_ERROR, "duplicate main function")
                    
                main_func_node = func
                continue

            # Check if the function has already been defined
            if func_name in self.functions:
                super().error(ErrorType.NAME_ERROR, "user-defined function was already defined")

            param_list = []
            for arg in func.get("args"):
                arg_name = arg.get("name")

                # Check it's not a duplicate
                if arg_name in param_list:
                    super().error(ErrorType.NAME_ERROR, "duplicate parameter name")
                param_list.append(arg_name)

            self.functions[func_name] = {"params": param_list, "body": func.get("body")}


        # Verify there exists a main function
        if main_func_node is None:
            super().error(ErrorType.NAME_ERROR, "main function not found")

        # Verify main is not called with args
        check_args = main_func_node.get("args")
        if len(check_args) > 0:
            super().error(ErrorType.NAME_ERROR, "main function is called with arguments")

        # Evaluate body
        body_node = main_func_node.get("body")
        self.eval_expr(body_node)


    def eval_expr(self, expr):
        match expr.elem_type:
            case InterpreterBase.INT_NODE | InterpreterBase.STRING_NODE:
                return expr.get("val")
            case InterpreterBase.QUALIFIED_NAME_NODE:
                return self.eval_qname(expr)
            case InterpreterBase.FCALL_NODE:
                return self.eval_func(expr)
            case InterpreterBase.VAR_DEF_NODE:
                return self.eval_vardef(expr)
            case InterpreterBase.SEQ_NODE:
                return self.eval_seq(expr)
            case _:
                super().error(ErrorType.FAULT_ERROR, "ast is unable to define type of node")

    def eval_func(self, func):
        func_name = func.get("fn").get("name")

        match func_name:
            case "main":
                super().error(ErrorType.NAME_ERROR, "main cannot be called within main")

            case "print":
                value_as_string = ""

                # Concat all args
                for string in func.get("args"):
                    value_to_concat = self.eval_expr(string)
                    value_as_string += str(value_to_concat)

                # Print end result string
                # value_as_string += "\n"
                super().output(value_as_string)

                return 0

            case "inputi":
                # Make sure inputi only receives one args
                display = func.get("args")
                if len(display) > 1:
                    super().error(ErrorType.NAME_ERROR, "inputi received more than one argument")

                # Display argument if there is any
                if len(display) == 1:
                    value_to_display = self.eval_expr(display[0])
                    value_as_string = str(value_to_display)
                    super().output(value_as_string)
                
                # Get input
                value_input = super().get_input()

                # See if input is int
                try:
                    return int(value_input)
                except ValueError:
                    return 0
            
            case "+" | "-" | "*" | "/":
                # Get the 2 args
                num = func.get("args")
                if len(num) != 2:
                    super().error(ErrorType.NAME_ERROR, "improper amount of argument received")

                # Get the int value of the two args
                num1 = self.eval_expr(num[0])
                num2 = self.eval_expr(num[1])
                if not isinstance(num1, int) or not isinstance(num2, int):
                    super().error(ErrorType.TYPE_ERROR, "an arithemtic operand is not an integer")

                return self.MATH_OPERATION[func_name](num1, num2)
            
            case _:
                # Custom function was not defined
                if func_name not in self.functions:
                    super().error(ErrorType.NAME_ERROR, "function not defined")

                defined_params = self.functions[func_name].get("params")
                if len(func.get("args")) != len(defined_params):
                    super().error(ErrorType.NAME_ERROR, "num of args does not match num of params")

                self.variable_stack.append({})
                arg_values = func.get("args")
                for i in range(len(defined_params)):
                    self.variable_stack[-1][defined_params[i]] = self.eval_expr(arg_values[i])

                final_result = self.eval_expr(self.functions[func_name].get("body"))

                self.variable_stack.pop()
                return final_result


    def eval_qname(self, qname):
        # Get var name
        var_name = qname.get("name")
        
        # Check if var is defined
        try:
            return self.variable_stack[-1][var_name]
        except KeyError:
            super().error(ErrorType.NAME_ERROR, "variable was not defined")

    def eval_vardef(self, vardef):
        # Get var name
        var_name = vardef.get("name")
        
        # Check if var name is already defined
        if var_name in self.vars:
            super().error(ErrorType.NAME_ERROR, "variable is already defined")
        
        # Define variable and its value
        self.vars[var_name] = self.eval_expr(vardef.get("val"))
        
        return
    
    def eval_seq(self, seq):
        # Evaluate all variable definitions
        for var_def_node in seq.get("vars"):
            self.eval_expr(var_def_node)
        
        result = None
        # Evaluate the body
        for expr in seq.get("exprs"):
            result = self.eval_expr(expr)

        # Return the result of the last expression
        return result