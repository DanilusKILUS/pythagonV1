# examples.py
EXAMPLES = {
    "Hello": '''# Пример: Hello
print "Hello, Pythagon!"
''',

    "Sum": '''# Сумма
let a = 7
let b = 5
print a + b
''',

    "IfElse": '''# if / else / end
let x = 10
if x > 5 then
  print "x > 5"
else
  print "x <= 5"
end
''',

    "Repeat": '''# repeat N times
let i = 0
repeat 3 times
  print "tick"
end
''',

    "Function": '''# Функции
function add(a,b)
  let s = a + b
  print s
end

call add(3,4)
''',

    "UseMath": '''# use math
use math
print math.pi
print math.sqrt(16)
''',

    "Tensorflow": '''# Tensorflow (если установлен)
use tensorflow
print tensorflow.version()
''',
}
