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

        # Evaluate the body of all variable definitions first
        arguments = func.get("args")
        arg_values = []
        for argument in arguments:
            arg_values.append(self.eval_expr(argument))

        match func_name:
            case "main":
                super().error(ErrorType.NAME_ERROR, "main cannot be called within main")

            case "print":
                value_as_string = ""

                # Concat all args
                for string in arg_values:
                    value_as_string += str(string)

                # Print end result string
                # value_as_string += "\n"
                super().output(value_as_string)

                return 0

            case "inputi":
                # Make sure inputi only receives one args
                if len(arg_values) > 1:
                    super().error(ErrorType.NAME_ERROR, "inputi received more than one argument")

                # Display argument if there is any
                if len(arg_values) == 1:
                    value_to_display = arg_values[0]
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
                if len(arg_values) != 2:
                    super().error(ErrorType.NAME_ERROR, "improper amount of argument received")

                # Get the int value of the two args
                if not isinstance(arg_values[0], int) or not isinstance(arg_values[1], int):
                    super().error(ErrorType.TYPE_ERROR, "an arithemtic operand is not an integer")

                return self.MATH_OPERATION[func_name](arg_values[0], arg_values[1])
            
            case _:
                # Custom function was not defined
                if func_name not in self.functions:
                    super().error(ErrorType.NAME_ERROR, "function not defined")

                # Check: makes sure arguments equal number of parameters
                defined_params = self.functions[func_name].get("params")
                if len(arg_values) != len(defined_params):
                    super().error(ErrorType.NAME_ERROR, "num of args does not match num of params")

                # Buillding up new scope
                param_dict = {}
                for i in range(len(defined_params)):
                    param_dict[defined_params[i]] = arg_values[i]

                saved_scope = self.variable_stack
                self.variable_stack = [param_dict]
                final_result = self.eval_expr(self.functions[func_name].get("body"))
                self.variable_stack = saved_scope

                return final_result


    def eval_qname(self, qname):
        # Get var name
        var_name = qname.get("name")
        
        # Check if var is defined in current or previous scope
        for variables in reversed(self.variable_stack):
            if var_name in variables:
                return variables[var_name]

        # If here now, that means var was not defined    
        super().error(ErrorType.NAME_ERROR, "variable was not defined")

    def eval_vardef(self, vardef):
        # Get var name
        var_name = vardef.get("name")
        
        # Check if var name is already defined
        if var_name in self.variable_stack[-1]:
            super().error(ErrorType.NAME_ERROR, "variable is already defined")
        
        # Define variable and its value
        self.variable_stack[-1][var_name] = self.eval_expr(vardef.get("val"))
        
        return
    
    def eval_seq(self, seq):
        # Create a new scope for variables
        self.variable_stack.append({})

        # Evaluate all variable definitions
        for var_def_node in seq.get("vars"):
            self.eval_expr(var_def_node)
        
        result = None
        # Evaluate the body
        for expr in seq.get("exprs"):
            result = self.eval_expr(expr)

        # About to exit scope, pop the current scope of variables
        self.variable_stack.pop()

        # Return the result of the last expression
        return result