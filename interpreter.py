# interpreter.py
# Минимальный интерпретатор языка Pythagon (строчно-блочный, простой и безопасный eval через ast)

import ast
from typing import Any, Dict, List, Optional
from stdlib import PYTHAGON_STDLIB

class PythagonError(Exception):
    pass

class PythagonInterpreter:
    def __init__(self):
        self.variables: Dict[str, Any] = {}
        self.functions: Dict[str, Dict] = {}
        # библиотеки загруженные через `use name`
        self.libs: Dict[str, Any] = {}
        # По умолчанию доступна базовая math библиотека под именем math
        # (не автозагрузка — нужно `use math`)
    
    # ------------- Парсинг/выполнение ----------------
    def execute(self, code: str) -> str:
        """
        Выполнить код Pythagon. Возвращает вывод (stdout-equivalent).
        Поддерживается:
          - комментарии начинаются с #
          - let <name> = <expr>
          - print <expr>
          - use <libname>
          - if <cond> then ... [else ...] end
          - repeat <N> times ... end
          - function name(arg1,arg2) ... end
          - call name(arg1, arg2)
        """
        lines = self._preprocess(code)
        i = 0
        out_lines: List[str] = []
        while i < len(lines):
            stmt = lines[i]
            if not stmt:
                i += 1
                continue

            # let
            if stmt.startswith("let "):
                try:
                    name, expr = stmt[4:].split("=", 1)
                except ValueError:
                    raise PythagonError(f"Неверный синтаксис let: {stmt}")
                name = name.strip()
                val = self._eval_expr(expr.strip())
                self.variables[name] = val
                i += 1
                continue

            # print
            if stmt.startswith("print "):
                expr = stmt[6:].strip()
                val = self._eval_expr(expr)
                out_lines.append(self._format_output(val))
                i += 1
                continue

            # use
            if stmt.startswith("use "):
                libname = stmt[4:].strip()
                self._use_lib(libname)
                i += 1
                continue

            # function definition
            if stmt.startswith("function "):
                # function name(arg1,arg2)
                header = stmt[len("function "):].strip()
                fname, rest = self._parse_func_header(header)
                # collect body until matching end
                body, jump = self._collect_block(lines, i+1)
                self.functions[fname] = {"params": rest, "body": body}
                i = jump
                continue

            # call function
            if stmt.startswith("call "):
                call_expr = stmt[len("call "):].strip()
                res = self._handle_call(call_expr)
                # If function returns value, print nothing automatically.
                i += 1
                continue

            # if ... then
            if stmt.startswith("if "):
                cond_part = stmt[3:].strip()
                # Possibly "if <cond> then" on one line
                if cond_part.endswith(" then"):
                    cond = cond_part[:-5].strip()
                else:
                    # Try splitting "if <cond> then <action>"
                    if " then " in stmt:
                        _, rest = stmt.split(" then ", 1)
                        cond, inline_action = cond_part.split(" then ", 1)
                    else:
                        raise PythagonError(f"Неверный if: {stmt}")
                # Collect block
                body, jump = self._collect_block(lines, i+1, accept_else=True)
                # body is dict {'then': [...], 'else': [...]}
                cond_val = self._eval_expr(cond)
                if cond_val:
                    out_lines += self._execute_block(body.get("then", []))
                else:
                    out_lines += self._execute_block(body.get("else", []))
                i = jump
                continue

            # repeat N times ... end
            if stmt.startswith("repeat "):
                rest = stmt[len("repeat "):].strip()
                if rest.endswith(" times"):
                    count_expr = rest[:-6].strip()
                elif " times " in rest:
                    count_expr = rest.split(" times", 1)[0].strip()
                else:
                    raise PythagonError(f"Неверный repeat: {stmt}")
                body, jump = self._collect_block(lines, i+1)
                count = self._eval_expr(count_expr)
                try:
                    count = int(count)
                except Exception:
                    raise PythagonError(f"repeat: count is not integer: {count}")
                for _ in range(count):
                    out_lines += self._execute_block(body)
                i = jump
                continue

            # unknown
            raise PythagonError(f"Неизвестная команда: {stmt}")

        return "\n".join(out_lines)

    # ------------- вспомогательные ----------------
    def _preprocess(self, code: str) -> List[str]:
        # Убираем \r\n -> \n, удаляем пустые строки и комментарии
        raw_lines = code.replace("\r\n", "\n").split("\n")
        lines: List[str] = []
        for ln in raw_lines:
            s = ln.strip()
            if not s:
                lines.append("")  # сохраняем пустую строку (для нумерации)
                continue
            # удаляем комментарии после #
            if "#" in s:
                s = s.split("#", 1)[0].strip()
            lines.append(s)
        return lines

    def _collect_block(self, lines: List[str], start_index: int, accept_else: bool=False):
        """
        Собрать блок до ближайшего 'end'. Если accept_else=True, то поддерживает 'else' раздел.
        Возвращает (body, next_index_after_end).
        Для if: возвращает {'then': [...], 'else': [...]}
        Для function/repeat: возвращает list of lines.
        """
        buf: List[str] = []
        i = start_index
        depth = 0
        if accept_else:
            then_buf: List[str] = []
            else_buf: List[str] = []
            in_else = False
            while i < len(lines):
                line = lines[i]
                if line.startswith("if "):
                    depth += 1
                    if not in_else:
                        then_buf.append(line)
                    else:
                        else_buf.append(line)
                    i += 1
                    continue
                if line == "end":
                    if depth == 0:
                        # end of this if-block
                        return ({"then": then_buf, "else": else_buf}, i+1)
                    else:
                        depth -= 1
                        if not in_else:
                            then_buf.append(line)
                        else:
                            else_buf.append(line)
                        i += 1
                        continue
                if line == "else" and depth == 0:
                    in_else = True
                    i += 1
                    continue
                # обычная строчка
                if not in_else:
                    then_buf.append(line)
                else:
                    else_buf.append(line)
                i += 1
            raise PythagonError("if без end")
        else:
            while i < len(lines):
                line = lines[i]
                if line.startswith(("function ", "if ", "repeat ")):
                    depth += 1
                    buf.append(line)
                    i += 1
                    continue
                if line == "end":
                    if depth == 0:
                        return (buf, i+1)
                    else:
                        depth -= 1
                        buf.append(line)
                        i += 1
                        continue
                buf.append(line)
                i += 1
            raise PythagonError("Блок без end")

    def _execute_block(self, block_lines: List[str]) -> List[str]:
        """Выполнить список строк как мини-программу (локально использует текущие env). Возвращает вывод."""
        saved_out: List[str] = []
        i = 0
        while i < len(block_lines):
            stmt = block_lines[i]
            if not stmt:
                i += 1
                continue
            if stmt.startswith("let "):
                name, expr = stmt[4:].split("=",1)
                name = name.strip()
                val = self._eval_expr(expr.strip())
                self.variables[name] = val
                i += 1
                continue
            if stmt.startswith("print "):
                val = self._eval_expr(stmt[6:].strip())
                saved_out.append(self._format_output(val))
                i += 1
                continue
            if stmt.startswith("call "):
                self._handle_call(stmt[len("call "):].strip())
                i += 1
                continue
            # nested if / repeat / function handled by execute() via collect_block? we can reuse execute for sub-block
            if stmt.startswith("if "):
                # reuse top-level logic: build a mini-code from the remainder starting here
                # compose the remaining lines, run execute on them until end, then skip consumed lines
                # Simpler: call execute on joined block starting at current i and stop at end of that if block
                sub_lines = block_lines[i:]
                joined = "\n".join(sub_lines)
                # execute will process whole remainder; to avoid complexity, call execute on the block and return outputs.
                # But to keep correct flow, parse block via _collect_block helper with accept_else True.
                body, jump = self._collect_block(block_lines, i+1, accept_else=True)
                cond_token = stmt[3:].strip()
                cond = cond_token[:-5].strip() if cond_token.endswith(" then") else cond_token
                cond_val = self._eval_expr(cond)
                if cond_val:
                    saved_out += self._execute_block(body.get("then", []))
                else:
                    saved_out += self._execute_block(body.get("else", []))
                # jump is index in block_lines after end
                i = jump
                continue
            if stmt.startswith("repeat "):
                rest = stmt[len("repeat "):].strip()
                if rest.endswith(" times"):
                    count_expr = rest[:-6].strip()
                else:
                    raise PythagonError(f"Неверный repeat в блоке: {stmt}")
                body, jump = self._collect_block(block_lines, i+1)
                cnt = self._eval_expr(count_expr)
                cnt = int(cnt)
                for _ in range(cnt):
                    saved_out += self._execute_block(body)
                i = jump
                continue

            raise PythagonError(f"Неизвестная команда в блоке: {stmt}")
        return saved_out

    # ------------- функции и вызовы ----------------
    def _parse_func_header(self, header: str):
        # header like: name(arg1,arg2)
        if "(" in header and header.endswith(")"):
            name = header.split("(",1)[0].strip()
            params_raw = header[len(name):].strip()
            params_raw = params_raw[1:-1].strip()  # inside parentheses
            params = [p.strip() for p in params_raw.split(",") if p.strip()]
            return name, params
        else:
            # no params
            return header.strip(), []

    def _handle_call(self, call_expr: str):
        """
        Вызов функции: либо пользовательская функция, либо stdlib: f(a,b) или lib.func(...)
        """
        # Простейший разбор: name(arg1,arg2)
        if "(" not in call_expr or not call_expr.endswith(")"):
            raise PythagonError(f"Неверный вызов: {call_expr}")
        name = call_expr.split("(",1)[0].strip()
        args_raw = call_expr[len(name):]
        args_raw = args_raw[1:-1].strip()
        args = []
        if args_raw:
            # простое разделение по запятым (не поддерживает запятые внутри выражений)
            for part in args_raw.split(","):
                args.append(self._eval_expr(part.strip()))
        # Если имя содержит точку => бібліотека или атрибут
        if "." in name:
            lib, func = name.split(".",1)
            if lib in self.libs:
                obj = self.libs[lib]
                if func in obj:
                    return obj[func](*args)
                else:
                    # support attribute chain for modules (e.g., math.pi)
                    attr = getattr(obj, func, None)
                    if callable(attr):
                        return attr(*args)
                    return attr
            else:
                raise PythagonError(f"Библиотека '{lib}' не загружена")
        # Пользовательская функция
        if name in self.functions:
            f = self.functions[name]
            params = f["params"]
            if len(params) != len(args):
                raise PythagonError(f"Неверное число аргументов при вызове {name}")
            # сохранить локальные переменные
            saved_vars = dict(self.variables)
            # установить параметры
            for p, a in zip(params, args):
                self.variables[p] = a
            # выполнить тело
            out = self._execute_block(f["body"])
            # восстановить глобальные переменные (параметры не сохраняются)
            self.variables = saved_vars
            return out
        raise PythagonError(f"Функция '{name}' не найдена")

    # ------------- библиотеки ----------------
    def _use_lib(self, libname: str):
        if libname in PYTHAGON_STDLIB:
            module = PYTHAGON_STDLIB[libname]
            self.libs[libname] = module
            # также делаем доступными имена как lib.name в expressions (через resolver)
        else:
            raise PythagonError(f"Библиотека {libname} не найдена")

    # ------------- выражения (безопасный eval) ----------------
    def _eval_expr(self, expr: str) -> Any:
        """
        Безопасно вычислить выражение через ast, поддерживает:
         - числа, строки
         - переменные
         - + - * / % // **, (), сравнения
         - вызовы функций только из self.libs (как math.sqrt -> если use math)
         - вызовы пользовательских функций через call <...> (не внутри выражения)
        """
        # Если строка в кавычках
        expr = expr.strip()
        if (expr.startswith('"') and expr.endswith('"')) or (expr.startswith("'") and expr.endswith("'")):
            return expr[1:-1]

        try:
            node = ast.parse(expr, mode="eval").body
            return self._eval_ast(node)
        except Exception:
            # fallback: если простое число
            try:
                if "." in expr:
                    return float(expr)
                else:
                    return int(expr)
            except:
                # возможно имя переменной
                if expr in self.variables:
                    return self.variables[expr]
                raise PythagonError(f"Невозможно вычислить выражение: {expr}")

    def _eval_ast(self, node: ast.AST):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Num):  # py<3.8
            return node.n
        if isinstance(node, ast.Str):
            return node.s
        if isinstance(node, ast.Name):
            if node.id in self.variables:
                return self.variables[node.id]
            # allow direct access to libs by name (e.g., math)
            if node.id in self.libs:
                return self.libs[node.id]
            raise PythagonError(f"Неизвестная переменная: {node.id}")
        if isinstance(node, ast.BinOp):
            left = self._eval_ast(node.left)
            right = self._eval_ast(node.right)
            return self._apply_binop(node.op, left, right)
        if isinstance(node, ast.UnaryOp):
            val = self._eval_ast(node.operand)
            return self._apply_unaryop(node.op, val)
        if isinstance(node, ast.Compare):
            left = self._eval_ast(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                right = self._eval_ast(comparator)
                if not self._apply_compare(op, left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.Call):
            # функция может быть: name(...) или attr like math.sqrt(...)
            if isinstance(node.func, ast.Attribute):
                # base.attr
                base = node.func.value
                if isinstance(base, ast.Name):
                    libname = base.id
                    attrname = node.func.attr
                    if libname not in self.libs:
                        raise PythagonError(f"Библиотека '{libname}' не загружена")
                    lib = self.libs[libname]
                    # lib can be dict or module-like
                    func = lib.get(attrname) if isinstance(lib, dict) else getattr(lib, attrname, None)
                    if func is None:
                        raise PythagonError(f"{libname}.{attrname} не найдено")
                    args = [self._eval_ast(a) for a in node.args]
                    return func(*args)
                else:
                    raise PythagonError("Неподдерживаемый вызов функции")
            elif isinstance(node.func, ast.Name):
                fname = node.func.id
                # if name is builtin from libs (like print) — but we don't expose print here
                # allow calling functions from libs directly only by lib.func; disallow raw calls except user functions
                # user functions cannot be called inside expression in this simple language
                if fname in self.variables and callable(self.variables[fname]):
                    args = [self._eval_ast(a) for a in node.args]
                    return self.variables[fname](*args)
                raise PythagonError("Встроенные вызовы внутри выражения не поддерживаются, используйте call")
            else:
                raise PythagonError("Неподдерживаемый тип вызова")
        if isinstance(node, ast.Attribute):
            # e.g., math.pi
            if isinstance(node.value, ast.Name):
                libname = node.value.id
                attr = node.attr
                if libname in self.libs:
                    lib = self.libs[libname]
                    # dict or module
                    return lib.get(attr) if isinstance(lib, dict) else getattr(lib, attr)
            raise PythagonError("Неподдерживаемая атрибуция")
        if isinstance(node, ast.List):
            return [self._eval_ast(elt) for elt in node.elts]
        if isinstance(node, ast.Tuple):
            return tuple(self._eval_ast(elt) for elt in node.elts)
        raise PythagonError(f"Неподдерживаемая конструкция в выражении: {ast.dump(node)}")

    def _apply_binop(self, op, left, right):
        if isinstance(op, ast.Add):
            return left + right
        if isinstance(op, ast.Sub):
            return left - right
        if isinstance(op, ast.Mult):
            return left * right
        if isinstance(op, ast.Div):
            return left / right
        if isinstance(op, ast.FloorDiv):
            return left // right
        if isinstance(op, ast.Mod):
            return left % right
        if isinstance(op, ast.Pow):
            return left ** right
        raise PythagonError(f"Неподдерживаемая бинарная операция {op}")

    def _apply_unaryop(self, op, val):
        if isinstance(op, ast.USub):
            return -val
        if isinstance(op, ast.UAdd):
            return +val
        if isinstance(op, ast.Not):
            return not val
        raise PythagonError(f"Неподдержуемая унарная операция {op}")

    def _apply_compare(self, op, left, right):
        if isinstance(op, ast.Eq):
            return left == right
        if isinstance(op, ast.NotEq):
            return left != right
        if isinstance(op, ast.Lt):
            return left < right
        if isinstance(op, ast.LtE):
            return left <= right
        if isinstance(op, ast.Gt):
            return left > right
        if isinstance(op, ast.GtE):
            return left >= right
        if isinstance(op, ast.Is):
            return left is right
        if isinstance(op, ast.IsNot):
            return left is not right
        raise PythagonError(f"Неподдерживаемая операция сравнения {op}")

    def _format_output(self, v: Any) -> str:
        if isinstance(v, list):
            return "[" + ", ".join(map(str, v)) + "]"
        return str(v)
