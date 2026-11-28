import operator
from brewparse import parse_program
from intbase import InterpreterBase, ErrorType

class CustomException(Exception):
    def __init__(self, message):
        super().__init__()
        self.message = message

class Interpreter(InterpreterBase):
    MATH_OPERATION = {
        "+": operator.add,
        "-": operator.sub,
        "*": operator.mul,
        "/": operator.floordiv,
        "==": operator.eq,
        "!=": operator.ne,
        "<": operator.lt,
        "<=": operator.le,
        ">": operator.gt,
        ">=": operator.ge
    }

    def __init__(self, console_output=True, inp=None, trace_output=False):
        super().__init__(console_output, inp)
        self.functions = {}

    def run(self, program):
        # Reset state
        self.functions = {}
        # How variable stacks and socpes should work:
        # Every time a new function that uses variables is evaluated (right now
        # it's only seq), a new scope is added. Inner scopes should be able to access
        # variable defintions in outer scopes
        # Every time there is new call to a user defined function, it's swaps to a new stack
        # (and also addes a new scope). Think of it like this: whenever we make a call to a
        # new function, we're no longer operating in the same realm as the previous function.
        # This makes sense if we have lots of coding experience because remember that in
        # user defined functions, we can only access parameter values and variables we define
        # in the function.
        self.variable_stack = [[]]

        # Parse source program
        ast = parse_program(program)

        # Inspect program node
        # Print is for debugging purposes
        # print(ast.get("functions"))
        functions = ast.get("functions")

        # Load all functions
        main_func_node = None
        for func in functions:
            func_name = func.get("name")

            # Check if the function of the same name has been defined
            if func_name not in self.functions:
                self.functions[func_name] = {}

            param_list = []
            for arg in func.get("args"):
                arg_name = arg.get("name")

                # Check it's not a duplicate
                if arg_name in param_list:
                    super().error(ErrorType.NAME_ERROR, "duplicate parameter name in user defined function")

                param_list.append(arg_name)

            # Check that the function overloading is valid
            if func_name in self.functions and len(param_list) in self.functions[func_name]:
                super().error(ErrorType.NAME_ERROR, "user-defined function was already defined")

            self.functions[func_name][len(param_list)] = {"params": param_list, "body": func.get("body")}


        # Check that there is a main function with 0 args                   
        if "main" not in self.functions or 0 not in self.functions.get("main"):
            super().error(ErrorType.NAME_ERROR, "main function not found")

        # Evaluate body, raise FaultError if there is an uncaught exception
        body_node = self.functions.get("main").get(0).get("body")
        try:
            self.eval_expr(body_node)
        except CustomException as e:
            super().error(ErrorType.FAULT_ERROR, "Exception " + str(e.message) + "not caught")


    def eval_expr(self, expr):
        match expr.elem_type:
            case InterpreterBase.INT_NODE | InterpreterBase.STRING_NODE | Interpreter.BOOL_NODE:
                return expr.get("val")
            case InterpreterBase.QUALIFIED_NAME_NODE:
                return self.eval_qname(expr)
            case InterpreterBase.LIST_NODE:
                return self.eval_list(expr)
            case InterpreterBase.FCALL_NODE:
                return self.eval_func(expr)
            case InterpreterBase.VAR_DEF_NODE:
                return self.eval_vardef(expr)
            case InterpreterBase.SEQ_NODE:
                return self.eval_seq(expr)
            case InterpreterBase.IF_NODE:
                return self.eval_if(expr)
            case InterpreterBase.NOT_NODE:
                return self.eval_not(expr)
            case InterpreterBase.LAMBDA_NODE:
                return self.eval_lambda(expr)
            case InterpreterBase.TRY_NODE:
                return self.eval_try(expr)
            case InterpreterBase.THROW_NODE:
                return self.eval_throw(expr)
            case InterpreterBase.COMP_NODE:
                return self.eval_list_comp(expr)
            case _:
                super().error(ErrorType.FAULT_ERROR, "ast is unable to define type of node")

    def eval_func(self, func):
        # Evaluate the body of all variable definitions first as required by spec
        arguments = func.get("args")
        arg_values = []
        for argument in arguments:
            arg_values.append(self.eval_expr(argument))

        # Check if the call is a computed call
        func_fn_check = func.get("fn")
        if func_fn_check.elem_type != InterpreterBase.QUALIFIED_NAME_NODE:
            return self.eval_func_then_call(func_fn_check, arg_values)
        
        func_name = func_fn_check.get("name")

        # Shadowing: If there is a local variable defined with the same name as a user defined
        # function, then use the local variable instead.
        for scope in self.variable_stack[-1]:
            if func_name in scope:
                return self.eval_func_then_call(func_fn_check, arg_values)

        match func_name:
            case "print":
                value_as_string = ""

                # Concat all args
                for string in arg_values:
                    value_as_string += self.value_to_string(string)

                # Print end result string
                super().output(value_as_string)

                return True

            case "inputi":
                # Make sure inputi only receives one args
                if len(arg_values) > 1:
                    super().error(ErrorType.NAME_ERROR, "inputi received more than one argument")

                # Display argument if there is any
                if len(arg_values) == 1:
                    value_to_display = arg_values[0]

                    # Manually convert boolean values to respective string values
                    if type(value_to_display) is bool:
                        if value_to_display:
                            value_as_string = "#t"
                        else:
                            value_as_string = "#f"
                    else:
                        value_as_string = str(value_to_display)

                    super().output(value_as_string)
                
                # Get input
                value_input = super().get_input()

                # Raise TypeError if input is none
                if value_input is None:
                    super().error(ErrorType.TYPE_ERROR, "inputi cannot receive no input")

                # See if input is int
                try:
                    return int(value_input)
                except ValueError:
                    return 0

            case "inputs":
                # Make sure inputi only receives one args
                if len(arg_values) > 1:
                    super().error(ErrorType.NAME_ERROR, "inputs received more than one argument")

                # Display argument if there is any
                if len(arg_values) == 1:
                    value_to_display = arg_values[0]    
            
                    # Manually convert boolean values to respective string values
                    if type(value_to_display) is bool:
                        if value_to_display:
                            value_as_string = "#t"
                        else:
                            value_as_string = "#f"
                    else:
                        value_as_string = str(value_to_display)
                
                    super().output(value_as_string)
                            
                # Get input
                value_input = super().get_input()
            
                # Return empty string if input is none, otherwise return input as string
                if value_input is None:
                    return ""
                else:
                    return str(value_input)
            
            case "+":
                # Get the 2 args
                if len(arg_values) != 2:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received for"
                    "add operator")
                
                # Function: Both are ints, add the int values together
                if type(arg_values[0]) is int and type(arg_values[1]) is int:
                    return self.MATH_OPERATION["+"](arg_values[0], arg_values[1])

                # Function: both are strings, concatenate both strings together
                if type(arg_values[0]) is str and type(arg_values[1]) is str:
                    return arg_values[0] + arg_values[1]

                # Error: "+" has operands that are not both ints or not both strings
                super().error(ErrorType.TYPE_ERROR, "add operator can only either add ints or " \
                "concatenate strings")
                
        
            case "-" | "*" | "/":
                # Get the 2 args
                if len(arg_values) != 2:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received"
                    "for subtract, times, or division operator")

                # Get the int value of the two args
                if type(arg_values[0]) is not int or type(arg_values[1]) is not int:
                    super().error(ErrorType.TYPE_ERROR, "an arithemtic operand is not an integer")

                # Automatically catches any divide by zero errors
                try:
                    return self.MATH_OPERATION[func_name](arg_values[0], arg_values[1])
                except ZeroDivisionError:
                    raise CustomException("div-by-zero")

            case "==" | "!=":
                if len(arg_values) != 2:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received"
                    "for equality/non-equality operators")

                if type(arg_values[0]) is not type(arg_values[1]) or (
                    type(arg_values[0]) is not int and type(arg_values[0]) is not str 
                    and type(arg_values[0]) is not bool):
                    super().error(ErrorType.TYPE_ERROR, "arguments are not the same type or " \
                        "equality/non-equality comparison is not supported for this type of args")

                return self.MATH_OPERATION[func_name](arg_values[0], arg_values[1])

            case "<" | "<=" | ">" | ">=":
                if len(arg_values) != 2:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received for"
                    "comparison operators")
            
                if type(arg_values[0]) is not type(arg_values[1]) or (
                    type(arg_values[0]) is not int and type(arg_values[0]) is not str ):
                    super().error(ErrorType.TYPE_ERROR, "arguments are not the same type or " \
                        "comparison is not supported for this type of args")
            
                return self.MATH_OPERATION[func_name](arg_values[0], arg_values[1])

            case "car":
                if len(arg_values) != 1:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received for car function")

                if type(arg_values[0]) is not list:
                    super().error(ErrorType.TYPE_ERROR, "car function cannot be called on non-list object")

                if len(arg_values[0]) < 1:
                    super().error(ErrorType.FAULT_ERROR, "car function cannot be called on an empty list")

                return arg_values[0][0]

            case "cdr":
                if len(arg_values) != 1:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received for cdr function")
                
                if type(arg_values[0]) is not list:
                    super().error(ErrorType.TYPE_ERROR, "cdr function cannot be called on non-list object")

                if len(arg_values[0]) < 1:
                    super().error(ErrorType.FAULT_ERROR, "cdr function cannot be called on an empty list")

                return arg_values[0][1:]

            case "cons":
                if len(arg_values) != 2:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received for cons function")

                if type(arg_values[1]) is not list:
                    super().error(ErrorType.TYPE_ERROR, "second argument of cons must be a list")

                return [arg_values[0]] + arg_values[1]

            case "append":
                if len(arg_values) != 2:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received for append function")

                if type(arg_values[0]) is not list or type(arg_values[1]) is not list:
                    super().error(ErrorType.TYPE_ERROR, "both arguments for append must be a list")

                return arg_values[0] + arg_values[1]

            case "length":
                if len(arg_values) != 1:
                    super().error(ErrorType.NAME_ERROR, "improper amount of arguments received for length function")

                if type(arg_values[0]) is not list:
                    super().error(ErrorType.TYPE_ERROR, "length function cannot be called on a non-list object")

                return len(arg_values[0])
            
            case _:
                return self.call_user_func(func_name, arg_values)
                

    # Helper function to help translate nested lists into strings
    def value_to_string(self, value):
        match value:
            case bool():
                if value:
                    return "#t"
                else:
                    return "#f"
        
            case list():
                # Empty string
                if len(value) == 0:
                    return "{}"

                list_string = "{" + self.value_to_string(value[0])

                for i in range(1, len(value)):
                    list_string += " " + self.value_to_string(value[i])

                return list_string + "}"
        
            case _:
                return str(value)

    # Helper function to help deal with evaluating computed calls, first-class functions, and lambdas
    def eval_func_then_call(self, func, arg_values):
            computed_call = self.eval_expr(func)
    
            if type(computed_call) is not tuple:
                super().error(ErrorType.TYPE_ERROR, "Call target evaluates to int, string, bool, or list")
    
            if computed_call[0] == "func":
                return self.call_user_func(computed_call[1], arg_values)
            
            elif computed_call[0] == "lambda":
                _, params, captured_vars, body = computed_call

                # Check if the num of args matches the num of params
                if len(arg_values) != len(params):
                    super().error(ErrorType.NAME_ERROR, "Num of args does not match num of params for lambda function")

                # Create param dict that matches param with arg value
                param_dict = {}
                for i in range(len(params)):
                    param_dict[params[i]] = arg_values[i]

                # Append the new scope to the stack
                self.variable_stack.append([captured_vars, param_dict])
                final_result = self.eval_expr(body)
                self.variable_stack.pop()

                return final_result

            else:
                super().error(ErrorType.FAULT_ERROR, "Something wrong with eval_func_then_call function")
                
    # Helper function to help deal with calling user functions
    def call_user_func(self, func_name, arg_values):
        # Custom function was not defined
        if func_name not in self.functions:
            super().error(ErrorType.NAME_ERROR, "function name not defined")
        
        # Check: makes sure arguments matches one of the functions that has that number
        # of params
        if len(arg_values) not in self.functions[func_name]:
            super().error(ErrorType.NAME_ERROR, "num of args does not match a function with " \
            "that num of params")
        
        # Create a new scope for function
        defined_params = self.functions[func_name][len(arg_values)].get("params")
        param_dict = {}
        for i in range(len(defined_params)):
            param_dict[defined_params[i]] = arg_values[i]

        # Append the new scope to the stack
        self.variable_stack.append([param_dict])
        final_result = self.eval_expr(self.functions[func_name][len(defined_params)].get("body"))
        self.variable_stack.pop()
        
        return final_result

    def eval_qname(self, qname):
        # Get var name
        var_name = qname.get("name")
        
        # Check if var is defined in current or previous scope
        for variables in reversed(self.variable_stack[-1]):
            if var_name in variables:
                return variables[var_name]

        # Check if var is storing a first-class function
        if var_name in self.functions:
            return ("func", var_name)

        # If here now, that means var was not defined    
        super().error(ErrorType.NAME_ERROR, "variable was not defined")

    def eval_vardef(self, vardef):
        # Evaluate initialized value first
        initialized_value = self.eval_expr(vardef.get("val"))
        
        # Check if var name is already defined
        var_name = vardef.get("name")
        if var_name in self.variable_stack[-1][-1]:
            super().error(ErrorType.NAME_ERROR, "variable is already defined")
        
        # Bind initialized value to variable
        self.variable_stack[-1][-1][var_name] = initialized_value
    
    def eval_seq(self, seq):
        # Create a new scope for variables
        self.variable_stack[-1].append({})

        # Evaluate all variable definitions
        for var_def_node in seq.get("vars"):
            self.eval_expr(var_def_node)
        
        result = None
        # Evaluate the body
        for expr in seq.get("exprs"):
            result = self.eval_expr(expr)

        # About to exit scope, pop the current scope of variables
        self.variable_stack[-1].pop()

        # Return the result of the last expression
        return result

    def eval_if(self, if_state):
        # Evaluate the condition statement
        cond_result = self.eval_expr(if_state.get("cond"))

        # Check: if statement must evaluate to true or false
        if type(cond_result) is not bool:
            super().error(ErrorType.TYPE_ERROR, "if statement must evaluate to a boolean")

        # Evaluate the appropriate statement based on result of condition statement
        if cond_result:
            return self.eval_expr(if_state.get("then_expr"))
        else:
            return self.eval_expr(if_state.get("else_expr"))

    def eval_not(self, not_state):
        # Evaluate the condition statement
        cond_result = self.eval_expr(not_state.get("op1"))

        # Check: if statement must evaluate to true or false
        if type(cond_result) is not bool:
            super().error(ErrorType.TYPE_ERROR, "statement within not operator must evaluate to a boolean")

        return not cond_result

    def eval_list(self, list_node):
        # Get element node list
        elements = list_node.get("elements")
        built_list = []

        # Building Python list from element list
        for element in elements:
            element_value = self.eval_expr(element)
            built_list.append(element_value)

        return built_list

    def eval_lambda(self, lambda_node):
        # Collect all lambda parameters
        param_list = []
        for arg in lambda_node.get("formals"):
            arg_name = arg.get("name")
        
            # Check it's not a duplicate
            if arg_name in param_list:
                super().error(ErrorType.NAME_ERROR, "duplicate parameter name in lambda expression")
        
            param_list.append(arg_name)

        # Create a single merged dict of variables in scope (closure)
        captured_vars = {}
        for scope in self.variable_stack[-1]:
            for var in scope:
                captured_vars[var] = scope[var]

        return ("lambda", param_list, captured_vars, lambda_node.get("body"))

    def eval_try(self, try_node):
        # Load all exceptions to check in this scope
        exceptions_to_check = {}
        for exception_hadling in try_node.get("catchers"):
            exception, body = self.eval_catch(exception_hadling)
            # First catch always wins
            if exception in exceptions_to_check:
                continue
            exceptions_to_check[exception] = body

        # Record the state of the stack before running try body
        scope_length = len(self.variable_stack)
        variable_length = len(self.variable_stack[-1])

        # Run the try block
        try:
            return self.eval_expr(try_node.get("body"))
        except CustomException as e:
            # Restore the state of the stack
            while (len(self.variable_stack) > scope_length):
                self.variable_stack.pop()
            while (len(self.variable_stack[-1]) > variable_length):
                self.variable_stack[-1].pop()

            # Now run exception check
            if e.message in exceptions_to_check:
                return self.eval_expr(exceptions_to_check[e.message])
            else:
                raise

    def eval_catch(self, catch_node):
        return (catch_node.get("tag"), catch_node.get("body"))

    def eval_throw(self, throw_node):
        thrown_value = self.eval_expr(throw_node.get("val"))

        # Make sure the result is a string
        if type(thrown_value) is not str:
            super().error(ErrorType.TYPE_ERROR, "throw is given a value that is not string")

        raise CustomException(thrown_value)

    def eval_list_comp(self, comp_node):
        # Create the source list
        source = []
        generator_lists = comp_node.get("generators")
        gen_var_names = []

        for generator_list in generator_lists:
            # Check for generator variable name repeats
            if generator_list.get("name") in gen_var_names:
                super().error(ErrorType.NAME_ERROR, "A comprehension generator variable name is repeated")

            # Check that a source does not evaluate to a non-list value
            add_source_list = self.eval_expr(generator_list.get("val"))
            if type(add_source_list) is not list:
                super().error(ErrorType.TYPE_ERROR, "A comprehension generator source evaluates to non-list value")

            source.append(add_source_list)
            gen_var_names.append(generator_list.get("name"))

        # Run the list comprehension helper
        results = []
        self.list_comp_helper(comp_node, [], source, results)
        return results
        
    def list_comp_helper(self, comp_node, chosen, source, results):
        # Case: we have not chosen a value for all variables 
        if (len(chosen) < len(source)):
            loop_level_list = source[len(chosen)]
            for item in loop_level_list:
                self.list_comp_helper(comp_node, chosen + [item], source, results)

        # Case: we have chosen a value for all variables
        else:
            # Building the scope of variables
            generator_dict = {}
            generator_list = comp_node.get("generators")
            for i in range(len(generator_list)):
                generator_dict[generator_list[i].get("name")] = chosen[i]

            self.variable_stack[-1].append(generator_dict)

            # Run through all the guards
            all_guards_passed = True
            guards_list = comp_node.get("guards")

            for guard in guards_list:
                guard_result = self.eval_expr(guard)

                # Guard experssion must evaluate to boolean
                if type(guard_result) is not bool:
                    super().error(ErrorType.TYPE_ERROR, "A guard expression does not evaluate to a boolean result")

                # End this particular combination early if it doesn't satisfy all guards
                elif not guard_result:
                    all_guards_passed = False
                    break

            # Run output call if all guards pass
            if all_guards_passed:
                eval_result = self.eval_expr(comp_node.get("fn"))
                results.append(eval_result)

            self.variable_stack[-1].pop()