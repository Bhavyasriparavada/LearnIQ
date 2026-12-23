"""Server-side question bank and quiz helpers for the LearnIQ OOP diagnostic."""

from collections import defaultdict
from pathlib import Path
from typing import Any


TOPICS = (
    "Classes and Objects",
    "Inheritance",
    "Polymorphism",
    "Encapsulation",
    "Abstraction",
    "Constructors",
)

# These tags describe specific distractors, not all wrong answers. Repeated tags
# across the paired questions provide evidence of a recurring misconception.
MISCONCEPTION_SIGNALS: dict[str, dict[int, str]] = {
    "co-01": {1: "class_instance_confusion"},
    "co-02": {0: "class_instance_confusion", 2: "class_instance_confusion"},
    "in-01": {2: "inheritance_restricts_subclass"},
    "in-02": {0: "inheritance_direction_confusion", 3: "inheritance_restricts_subclass"},
    "po-01": {3: "polymorphism_inheritance_confusion"},
    "po-02": {0: "polymorphism_encapsulation_confusion"},
    "en-01": {1: "encapsulation_duplication_confusion"},
    "en-02": {0: "encapsulation_hides_everything"},
    "ab-01": {1: "abstraction_exposes_implementation"},
    "ab-02": {1: "abstraction_forces_same_implementation"},
    "ct-01": {1: "constructor_lifecycle_confusion"},
    "ct-02": {2: "constructor_lifecycle_confusion"},
    "c-var-01": {1: "c_variable_declaration_order"},
    "c-var-02": {0: "c_assignment_comparison_confusion"},
    "c-type-01": {1: "c_character_type_confusion"},
    "c-type-02": {1: "c_integer_decimal_confusion"},
    "c-op-01": {1: "c_remainder_confusion"},
    "c-op-02": {0: "c_assignment_comparison_confusion"},
    "c-loop-01": {1: "c_loop_purpose_confusion"},
    "c-loop-02": {0: "c_loop_boundary_confusion"},
    "c-array-01": {1: "c_array_index_confusion"},
    "c-func-01": {1: "c_function_control_keyword_confusion"},
}

# Correct-option indexes and explanations stay in Python and are never sent to the quiz page.
QUESTIONS: tuple[dict[str, Any], ...] = (
    {
        "id": "co-01",
        "topic": "Classes and Objects",
        "difficulty": "Beginner",
        "prompt": "In Java, what is a class?",
        "options": [
            "A blueprint that describes data and behavior for its objects",
            "A single value stored in a variable",
            "A command that always runs when a program starts",
            "A copy of an object saved to a file",
        ],
        "answer": 0,
        "explanation": "A class defines the structure and behavior that objects created from it can share.",
    },
    {
        "id": "co-02",
        "topic": "Classes and Objects",
        "difficulty": "Intermediate",
        "prompt": "A Java `Robot` class defines a `charge()` method. What does `Robot unit = new Robot();` create?",
        "options": [
            "A new class named `unit`",
            "An object (instance) of the `Robot` class",
            "A method called `Robot`",
            "A parent class for `Robot`",
        ],
        "answer": 1,
        "explanation": "In Java, `new Robot()` constructs an instance. The variable `unit` refers to that `Robot` object.",
    },
    {
        "id": "in-01",
        "topic": "Inheritance",
        "difficulty": "Beginner",
        "prompt": "What is the main purpose of inheritance between classes?",
        "options": [
            "To let a subclass reuse or extend behavior from a parent class",
            "To make every object share the same identity",
            "To prevent a class from having methods",
            "To convert a method into a variable",
        ],
        "answer": 0,
        "explanation": "Inheritance lets a subclass build on a parent class's attributes and methods, reducing duplication and supporting specialization.",
    },
    {
        "id": "in-02",
        "topic": "Inheritance",
        "difficulty": "Intermediate",
        "prompt": "In Java, `class Falcon extends Drone { }` is declared. Which statement is correct?",
        "options": [
            "`Drone` inherits from `Falcon`",
            "`Falcon` is a subclass of `Drone`",
            "`Falcon` and `Drone` must be the same object",
            "`Falcon` cannot define its own methods",
        ],
        "answer": 1,
        "explanation": "In Java, `extends Drone` declares `Drone` as the superclass and `Falcon` as its subclass.",
    },
    {
        "id": "po-01",
        "topic": "Polymorphism",
        "difficulty": "Beginner",
        "prompt": "What does polymorphism allow objects of different classes to do?",
        "options": [
            "Respond to the same operation in their own appropriate ways",
            "Share one memory address at all times",
            "Avoid having any methods",
            "Automatically become subclasses of each other",
        ],
        "answer": 0,
        "explanation": "Polymorphism means a common interface or operation can produce behavior suited to each object's type.",
    },
    {
        "id": "po-02",
        "topic": "Polymorphism",
        "difficulty": "Intermediate",
        "prompt": "Both `Circle` and `Square` implement `area()`. A loop calls `shape.area()` for each object. What OOP idea does this best demonstrate?",
        "options": [
            "Encapsulation",
            "Constructor chaining",
            "Polymorphism",
            "Variable shadowing",
        ],
        "answer": 2,
        "explanation": "The same `area()` call works for different shape types, with each implementation calculating its own area.",
    },
    {
        "id": "en-01",
        "topic": "Encapsulation",
        "difficulty": "Beginner",
        "prompt": "Which description best matches encapsulation?",
        "options": [
            "Bundling data with related methods and controlling access to internal state",
            "Copying every method into every object manually",
            "Writing all program code in one function",
            "Creating a subclass for every variable",
        ],
        "answer": 0,
        "explanation": "Encapsulation groups data and the operations on it, while exposing a controlled interface to protect valid state.",
    },
    {
        "id": "en-02",
        "topic": "Encapsulation",
        "difficulty": "Intermediate",
        "prompt": "A Java `BankAccount` keeps `balance` private and checks withdrawals in a `withdraw()` method. Why is this encapsulation?",
        "options": [
            "It hides the entire account from the program",
            "It controls how internal balance state is changed",
            "It makes every account inherit from a bank",
            "It removes the need to create account objects",
        ],
        "answer": 1,
        "explanation": "The private field hides internal state, and the method provides a controlled way to change it while protecting the no-overdraft rule.",
    },
    {
        "id": "ab-01",
        "topic": "Abstraction",
        "difficulty": "Beginner",
        "prompt": "What is abstraction in object-oriented design?",
        "options": [
            "Showing essential operations while hiding unnecessary implementation detail",
            "Making every implementation detail public",
            "Repeating the same code in multiple classes",
            "Storing an object inside a text file",
        ],
        "answer": 0,
        "explanation": "Abstraction provides a simpler view of what something does without requiring users to know every internal step.",
    },
    {
        "id": "ab-02",
        "topic": "Abstraction",
        "difficulty": "Intermediate",
        "prompt": "A Java `Notifier` interface declares `send()`. Email and text-message classes implement it differently. What does the interface provide?",
        "options": [
            "Exposing a useful operation while hiding delivery details",
            "Forcing both services to use the same internal code",
            "Turning both services into one object",
            "Preventing either service from being extended",
        ],
        "answer": 0,
        "explanation": "The interface exposes the essential `send()` operation while each implementing class hides its own delivery details.",
    },
    {
        "id": "ct-01",
        "topic": "Constructors",
        "difficulty": "Beginner",
        "prompt": "In Java, what is the purpose of a constructor such as `Agent(String name)`?",
        "options": [
            "To initialize a newly created object's fields",
            "To delete the class after one use",
            "To declare that a class has no methods",
            "To import the class from another file",
        ],
        "answer": 0,
        "explanation": "Java calls a matching constructor when an object is created, allowing its fields to be initialized.",
    },
    {
        "id": "ct-02",
        "topic": "Constructors",
        "difficulty": "Intermediate",
        "prompt": "Given `Agent(String name) { this.name = name; }`, what happens when `new Agent(\"Nova\")` is evaluated?",
        "options": [
            "A new `Agent` is created and its `name` field is initialized to `\"Nova\"`",
            "The class is renamed to `Nova`",
            "The `name` attribute is deleted after initialization",
            "A second parent class named `Nova` is created",
        ],
        "answer": 0,
        "explanation": "The constructor receives the argument `\"Nova\"` and assigns it to the new object's field through `this.name`.",
    },
    {
        "id": "co-03",
        "topic": "Classes and Objects",
        "difficulty": "Advanced",
        "prompt": "A Java class has a static field `count` and an instance field `id`. Which statement about two separately created objects is correct?",
        "options": [
            "Each object has its own `count`, while both share one `id`",
            "Both objects share the class-level `count`, but each has its own `id`",
            "Both fields are always shared because they are declared in one class",
            "Neither field can be accessed through an object",
        ],
        "answer": 1,
        "explanation": "A static field belongs to the class and is shared; each instance has its own copy of a non-static field.",
    },
    {
        "id": "in-03",
        "topic": "Inheritance",
        "difficulty": "Advanced",
        "prompt": "A Java subclass overrides a concrete parent method. Which design rule makes that override safest for callers?",
        "options": [
            "The override should preserve the behavior promises callers rely on",
            "The override must make the method private",
            "The override must return an unrelated type",
            "The parent method must be called twice",
        ],
        "answer": 0,
        "explanation": "A subtype should remain usable wherever its parent is expected, preserving the parent's documented behavioral contract.",
    },
    {
        "id": "po-03",
        "topic": "Polymorphism",
        "difficulty": "Advanced",
        "prompt": "In Java, `Shape s = new Circle(); s.draw();` calls an overridden instance method. Which implementation normally runs?",
        "options": [
            "The `Shape` implementation, because the variable is declared as `Shape`",
            "The `Circle` implementation, based on the object's runtime type",
            "Both implementations always run automatically",
            "Neither; overridden methods cannot be called through a parent reference",
        ],
        "answer": 1,
        "explanation": "Overridden instance methods use dynamic dispatch: Java selects the implementation from the runtime object's class.",
    },
    {
        "id": "en-03",
        "topic": "Encapsulation",
        "difficulty": "Advanced",
        "prompt": "A class returns its internal mutable `ArrayList` directly from a getter. What is the main encapsulation risk?",
        "options": [
            "Callers can mutate the class's internal state without using its rules",
            "The getter automatically becomes a constructor",
            "The list can no longer contain objects",
            "Java converts the list into a static field",
        ],
        "answer": 0,
        "explanation": "Returning the mutable internal collection exposes representation; callers can change it without passing through controlled methods.",
    },
    {
        "id": "ab-03",
        "topic": "Abstraction",
        "difficulty": "Advanced",
        "prompt": "A Java service accepts a `Storage` interface, while file and cloud classes implement it. What is the main design benefit?",
        "options": [
            "The service can depend on the required behavior without depending on one storage implementation",
            "The interface forces both storage classes to share identical internal code",
            "The service can only use one storage object ever",
            "The interface removes the need to implement its declared methods",
        ],
        "answer": 0,
        "explanation": "Depending on an abstraction separates the service from implementation details and allows different implementations to be substituted.",
    },
    {
        "id": "ct-03",
        "topic": "Constructors",
        "difficulty": "Advanced",
        "prompt": "A Java subclass constructor must initialize its superclass. Where must an explicit `super(...)` constructor call appear?",
        "options": [
            "As the first statement in the subclass constructor",
            "As the last statement after all fields are set",
            "Inside a static initializer only",
            "After the constructor returns",
        ],
        "answer": 0,
        "explanation": "An explicit superclass constructor invocation must be the first statement in a Java constructor so the parent portion is initialized first.",
    },
    {
        "id": "co-04",
        "topic": "Classes and Objects",
        "difficulty": "Beginner",
        "prompt": "If `Book` is a Java class, which expression creates a new `Book` object?",
        "options": ["`Book.create`", "`new Book()`", "`class Book`", "`Book extends Object`"],
        "answer": 1,
        "explanation": "The `new` keyword invokes a constructor and creates an instance of the class.",
    },
    {
        "id": "co-05",
        "topic": "Classes and Objects",
        "difficulty": "Intermediate",
        "prompt": "Two `Player` objects are created. Each has a non-static `score` field. What is true?",
        "options": ["Changing one player's score changes both", "Each player has its own score field", "The score field belongs only to the class", "Neither object can store a score"],
        "answer": 1,
        "explanation": "A non-static field is instance state, so each object has its own value.",
    },
    {
        "id": "in-04",
        "topic": "Inheritance",
        "difficulty": "Beginner",
        "prompt": "In Java, a `Puppy` class extends `Animal`. Which class is the parent?",
        "options": ["Puppy", "Animal", "Both are parents of each other", "Neither class is related"],
        "answer": 1,
        "explanation": "The class named after `extends` is the superclass; `Animal` is the parent of `Puppy`.",
    },
    {
        "id": "in-05",
        "topic": "Inheritance",
        "difficulty": "Intermediate",
        "prompt": "A Java subclass adds a `boost()` method not present in its superclass. Is this allowed?",
        "options": ["Yes, a subclass can add its own methods", "No, a subclass can only copy parent methods", "Only if the superclass is an interface", "Only if `boost()` is static"],
        "answer": 0,
        "explanation": "A subclass can extend inherited behavior by declaring additional methods of its own.",
    },
    {
        "id": "po-04",
        "topic": "Polymorphism",
        "difficulty": "Beginner",
        "prompt": "A `Dog` and a `Cat` each provide their own `makeSound()` method. What can a shared `Animal` reference support?",
        "options": ["Calling `makeSound()` and getting behavior for the actual object", "Calling only the `Dog` version", "Changing both objects into one class", "Preventing either method from running"],
        "answer": 0,
        "explanation": "A common parent reference can refer to either object, and an overridden method uses that object's implementation.",
    },
    {
        "id": "po-05",
        "topic": "Polymorphism",
        "difficulty": "Intermediate",
        "prompt": "A Java method accepts `List<String>`. It can work with an `ArrayList<String>` or `LinkedList<String>`. What design idea does this show?",
        "options": ["Coding to a common abstraction", "Constructor overloading", "Private-field access", "Class duplication"],
        "answer": 0,
        "explanation": "The method uses the shared `List` contract rather than depending on one concrete implementation.",
    },
    {
        "id": "en-04",
        "topic": "Encapsulation",
        "difficulty": "Beginner",
        "prompt": "Why might a Java field be declared `private`?",
        "options": ["To require controlled access through the class's methods", "To make it shared by every class", "To make the field disappear at runtime", "To turn it into a constructor"],
        "answer": 0,
        "explanation": "Private access prevents direct use from unrelated classes so the class can control how its state is read or changed.",
    },
    {
        "id": "en-05",
        "topic": "Encapsulation",
        "difficulty": "Intermediate",
        "prompt": "A `Temperature` class rejects values below absolute zero in `setCelsius`. What is the method protecting?",
        "options": ["A valid invariant of the object's state", "The class name from being changed", "The order of methods in the file", "A subclass from having a constructor"],
        "answer": 0,
        "explanation": "The setter centralizes validation, keeping the object's state within a valid range.",
    },
    {
        "id": "ab-04",
        "topic": "Abstraction",
        "difficulty": "Beginner",
        "prompt": "When using a car's steering wheel, which detail can the driver usually ignore?",
        "options": ["The internal mechanics that turn the wheels", "The direction they want to travel", "The existence of the steering control", "The need to steer"],
        "answer": 0,
        "explanation": "The control offers a simple operation while hiding the mechanism that performs it.",
    },
    {
        "id": "ab-05",
        "topic": "Abstraction",
        "difficulty": "Intermediate",
        "prompt": "Why can an interface help hide implementation details?",
        "options": ["Callers can rely on declared operations without depending on each class's internal code", "It copies implementation code into every caller", "It forces all implementers to use the same algorithm", "It makes implementations impossible to replace"],
        "answer": 0,
        "explanation": "An interface exposes a contract; concrete classes can fulfill it with different internal implementations.",
    },
    {
        "id": "ct-04",
        "topic": "Constructors",
        "difficulty": "Beginner",
        "prompt": "In Java, what is a constructor's name?",
        "options": ["The same as its class name", "Always `initialize`", "Any name chosen by the programmer", "The name of its first field"],
        "answer": 0,
        "explanation": "A Java constructor has the same name as its class and has no return type.",
    },
    {
        "id": "ct-05",
        "topic": "Constructors",
        "difficulty": "Intermediate",
        "prompt": "A Java class has `Gadget()` and `Gadget(String model)` constructors. What feature is demonstrated?",
        "options": ["Constructor overloading", "Method overriding", "Multiple inheritance", "Encapsulation"],
        "answer": 0,
        "explanation": "Constructors with the same class name and different parameter lists are overloaded.",
    },
        {
            "id": "co-rem-01", "topic": "Classes and Objects", "difficulty": "Foundational",
            "prompt": "A class named `Lamp` describes what lamps contain and can do. What is `Lamp`?",
            "options": ["A blueprint for creating lamp objects", "One specific lamp object", "A variable value", "A loop"],
            "answer": 0, "explanation": "A class is the blueprint; an object is one instance created from that blueprint.",
        },
        {
            "id": "in-rem-01", "topic": "Inheritance", "difficulty": "Foundational",
            "prompt": "If `class Cat extends Animal`, which class can reuse or extend the other's behavior?",
            "options": ["Cat can reuse or extend Animal's behavior", "Animal inherits from Cat", "Neither class can have methods", "Cat and Animal become one object"],
            "answer": 0, "explanation": "The subclass `Cat` inherits from its superclass `Animal` and may add its own behavior.",
        },
        {
            "id": "po-rem-01", "topic": "Polymorphism", "difficulty": "Foundational",
            "prompt": "Two different shape objects can both respond to `draw()`. What does this illustrate?",
            "options": ["The same operation can have type-specific behavior", "Both objects must be identical", "The method is a constructor", "One object has no class"],
            "answer": 0, "explanation": "Polymorphism allows a shared operation such as `draw()` to behave appropriately for each object's type.",
        },
        {
            "id": "en-rem-01", "topic": "Encapsulation", "difficulty": "Foundational",
            "prompt": "Why might a class provide a method to update a private balance instead of exposing the field directly?",
            "options": ["The method can control and validate changes", "Private fields cannot store values", "Methods are required to create classes", "It makes the balance shared by all objects"],
            "answer": 0, "explanation": "A controlled method can validate changes and help keep an object's internal state valid.",
        },
        {
            "id": "ab-rem-01", "topic": "Abstraction", "difficulty": "Foundational",
            "prompt": "A user presses a printer's Print button without knowing its internal steps. What idea does this show?",
            "options": ["Abstraction", "Inheritance", "Variable assignment", "Constructor overloading"],
            "answer": 0, "explanation": "Abstraction exposes a useful operation while hiding the details of how it is carried out.",
        },
        {
            "id": "ct-rem-01", "topic": "Constructors", "difficulty": "Foundational",
            "prompt": "When is a Java constructor typically used?",
            "options": ["When a new object is created, to initialize it", "Every time a loop repeats", "Only when a class is deleted", "To compare two objects"],
            "answer": 0, "explanation": "A constructor runs during object creation and can initialize the new object's state.",
        },
)

C_TOPICS = (
    "Variables",
    "Data Types",
    "Operators",
    "Loops",
    "Arrays",
    "Functions",
)

LEARNING_TIPS = {
    "Classes and Objects": "Think of the class as a plan and each object as one item built from that plan.",
    "Inheritance": "Read an `extends` declaration from left to right: the child extends the parent named after it.",
    "Polymorphism": "Focus on the object that exists at runtime; it can provide its own version of a shared operation.",
    "Encapsulation": "Ask what state is protected and which methods are allowed to change it.",
    "Abstraction": "Look for the simple operation a caller uses, then separate it from the hidden implementation steps.",
    "Constructors": "A constructor runs when an object is created and is commonly used to set its starting values.",
    "Variables": "Separate the variable's type, name, and current value when reading a declaration.",
    "Data Types": "Choose a type based on the kind of value: whole number, decimal value, or single character.",
    "Operators": "Keep assignment (`=`) separate from comparison (`==`) and remainder (`%`).",
    "Loops": "Trace the loop's starting value, condition, and update one step at a time.",
    "Arrays": "C arrays start at index zero; for an array of length N, valid indexes run from 0 to N - 1.",
    "Functions": "Read a function declaration from left to right: return type, name, then parameters.",
}

C_QUESTIONS: tuple[dict[str, Any], ...] = (
    {
        "id": "c-var-01", "topic": "Variables", "difficulty": "Beginner",
        "prompt": "Which statement correctly declares an integer variable named `age` in C?",
        "options": ["`int age;`", "`age int;`", "`integer age;`", "`var age;`"],
        "answer": 0, "explanation": "C declares a variable by writing its type followed by its name, such as `int age;`.",
    },
    {
        "id": "c-var-02", "topic": "Variables", "difficulty": "Beginner",
        "prompt": "Which assignment stores the value 10 in an integer variable named `count`?",
        "options": ["`count == 10;`", "`int count = 10;`", "`count := 10;`", "`10 = count;`"],
        "answer": 1, "explanation": "The declaration `int count = 10;` creates the integer variable and initializes it to 10.",
    },
    {
        "id": "c-type-01", "topic": "Data Types", "difficulty": "Beginner",
        "prompt": "Which C data type is commonly used to store a single character?",
        "options": ["`char`", "`word`", "`text`", "`letter`"],
        "answer": 0, "explanation": "The `char` type stores a single character, written with single quotes such as `'A'`.",
    },
    {
        "id": "c-type-02", "topic": "Data Types", "difficulty": "Beginner",
        "prompt": "Which type is designed to store a whole-number value such as 42?",
        "options": ["`int`", "`float`", "`char`", "`void`"],
        "answer": 0, "explanation": "The `int` type is used for integer values without a fractional part.",
    },
    {
        "id": "c-op-01", "topic": "Operators", "difficulty": "Beginner",
        "prompt": "What is the value of `7 % 3` in C?",
        "options": ["`1`", "`2`", "`3`", "`0`"],
        "answer": 0, "explanation": "The remainder operator `%` gives the remainder after integer division; 7 divided by 3 leaves 1.",
    },
    {
        "id": "c-op-02", "topic": "Operators", "difficulty": "Beginner",
        "prompt": "Which operator checks whether two values are equal in C?",
        "options": ["`=`", "`==`", "`!=`", "`<=`"],
        "answer": 1, "explanation": "`==` compares two values for equality. A single `=` assigns a value.",
    },
    {
        "id": "c-loop-01", "topic": "Loops", "difficulty": "Beginner",
        "prompt": "Which loop is commonly used when you know in advance how many times to repeat?",
        "options": ["`for`", "`switch`", "`if`", "`return`"],
        "answer": 0, "explanation": "A `for` loop puts its initialization, condition, and update together, making it useful for counted repetition.",
    },
    {
        "id": "c-loop-02", "topic": "Loops", "difficulty": "Beginner",
        "prompt": "How many times does `for (int i = 0; i < 3; i++)` run its loop body?",
        "options": ["2 times", "3 times", "4 times", "It never runs"],
        "answer": 1, "explanation": "The values of `i` are 0, 1, and 2. When `i` becomes 3, the condition is false.",
    },
    {
        "id": "c-array-01", "topic": "Arrays", "difficulty": "Beginner",
        "prompt": "In C, what is the index of the first element in an array?",
        "options": ["0", "1", "-1", "It depends on the array name"],
        "answer": 0, "explanation": "C arrays use zero-based indexing, so the first element is at index 0.",
    },
    {
        "id": "c-func-01", "topic": "Functions", "difficulty": "Beginner",
        "prompt": "Which keyword sends a value back from a C function to its caller?",
        "options": ["`return`", "`break`", "`continue`", "`case`"],
        "answer": 0, "explanation": "A function uses `return` to send its result back to the code that called it.",
    },
        {
            "id": "c-var-rem-01", "topic": "Variables", "difficulty": "Foundational",
            "prompt": "In `int score = 5;`, which part is the variable's name?",
            "options": ["`score`", "`int`", "`5`", "`;`"],
            "answer": 0, "explanation": "`int` is the type, `score` is the variable name, and `5` is its initial value.",
        },
        {
            "id": "c-type-rem-01", "topic": "Data Types", "difficulty": "Foundational",
            "prompt": "Which type would you choose for a value that can include a decimal part, such as 3.5?",
            "options": ["`float`", "`char`", "`int`", "`void`"],
            "answer": 0, "explanation": "A `float` can represent numbers with a fractional part, such as 3.5.",
        },
        {
            "id": "c-op-rem-01", "topic": "Operators", "difficulty": "Foundational",
            "prompt": "Which operator assigns the value on its right to a variable on its left?",
            "options": ["`=`", "`==`", "`!=`", "`%`"],
            "answer": 0, "explanation": "A single equals sign `=` assigns a value. `==` compares two values.",
        },
        {
            "id": "c-loop-rem-01", "topic": "Loops", "difficulty": "Foundational",
            "prompt": "What does a loop help a C program do?",
            "options": ["Repeat a block of instructions", "Declare a new data type", "Store several values in an array", "Return from every function"],
            "answer": 0, "explanation": "A loop repeats a block of code while a condition or repetition rule allows it.",
        },
        {
            "id": "c-array-rem-01", "topic": "Arrays", "difficulty": "Foundational",
            "prompt": "If `int values[3]` is an array, which index refers to its first element?",
            "options": ["`values[0]`", "`values[1]`", "`values[3]`", "`values[-1]`"],
            "answer": 0, "explanation": "C arrays start at index 0, so `values[0]` is the first element.",
        },
        {
            "id": "c-func-rem-01", "topic": "Functions", "difficulty": "Foundational",
            "prompt": "What does calling a function do?",
            "options": ["Runs the instructions defined by that function", "Creates an array automatically", "Ends the entire program every time", "Changes all variables into characters"],
            "answer": 0, "explanation": "Calling a function transfers control to its body so its instructions can run.",
        },
        {
            "id": "c-var-03", "topic": "Variables", "difficulty": "Intermediate",
            "prompt": "After `int score = 4; score = score + 3;`, what is the value of `score`?",
            "options": ["7", "4", "3", "1"],
            "answer": 0, "explanation": "The expression adds 3 to the current value 4 and assigns the result, 7, back to `score`.",
        },
        {
            "id": "c-type-03", "topic": "Data Types", "difficulty": "Intermediate",
            "prompt": "Which declaration best stores an approximate value of 2.75 in C?",
            "options": ["`float price = 2.75f;`", "`int price = 2.75;`", "`char price = 2.75;`", "`void price = 2.75;`"],
            "answer": 0, "explanation": "A `float` is intended for values with a fractional part; the `f` suffix marks a float literal.",
        },
        {
            "id": "c-op-03", "topic": "Operators", "difficulty": "Intermediate",
            "prompt": "What does `x += 2` do when `x` initially equals 5?",
            "options": ["Adds 2 to x, so x becomes 7", "Compares x with 2", "Sets x to 2 and returns 5", "Divides x by 2"],
            "answer": 0, "explanation": "The compound assignment `x += 2` is equivalent to `x = x + 2`.",
        },
        {
            "id": "c-loop-03", "topic": "Loops", "difficulty": "Intermediate",
            "prompt": "How many times does `for (int i = 1; i <= 4; i++)` run?",
            "options": ["4 times", "3 times", "5 times", "It never runs"],
            "answer": 0, "explanation": "The loop runs for `i` values 1, 2, 3, and 4, then stops when `i` becomes 5.",
        },
        {
            "id": "c-array-02", "topic": "Arrays", "difficulty": "Intermediate",
            "prompt": "For `int values[3] = {4, 8, 12};`, what is `values[2]`?",
            "options": ["12", "8", "4", "3"],
            "answer": 0, "explanation": "Array positions start at zero: index 0 is 4, index 1 is 8, and index 2 is 12.",
        },
        {
            "id": "c-func-02", "topic": "Functions", "difficulty": "Intermediate",
            "prompt": "A function is declared as `int add(int a, int b)`. What does the first `int` specify?",
            "options": ["The type of value the function returns", "The number of times it runs", "The type of the function name", "That the function has no parameters"],
            "answer": 0, "explanation": "The return type before the function name specifies that `add` returns an integer value.",
        },
)


DIAGNOSTIC_QUESTION_IDS = (
    "co-01", "co-02", "in-01", "in-02", "po-01", "po-02",
    "en-01", "en-02", "ab-01", "ab-02", "ct-01", "ct-02",
)
C_DIAGNOSTIC_QUESTION_IDS = (
    "c-var-01", "c-var-02", "c-type-01", "c-type-02", "c-op-01", "c-op-02",
    "c-loop-01", "c-loop-02", "c-array-01", "c-func-01",
)


def public_question(question: dict[str, Any], number: int, selection_reason: str | None = None) -> dict[str, Any]:
    """Return only fields safe to send to a quiz-taking browser."""
    public = {
        "id": question["id"],
        "number": number,
        "topic": question["topic"],
        "difficulty": question["difficulty"],
        "prompt": question["prompt"],
        "options": list(question["options"]),
    }
    if selection_reason:
        public["selection_reason"] = selection_reason
    return public


def new_quiz_order(
    question_ids: list[str] | tuple[str, ...] | None = None,
    questions: tuple[dict[str, Any], ...] = QUESTIONS,
    topics: tuple[str, ...] = TOPICS,
) -> list[str]:
    """Order selected questions in stable topic blocks, easiest difficulty first."""
    by_topic: dict[str, list[str]] = defaultdict(list)
    for question in questions:
        if question_ids is None or question["id"] in question_ids:
            by_topic[question["topic"]].append(question["id"])
    if not by_topic:
        return []
    topic_order = [topic for topic in topics if topic in by_topic]
    question_by_id = {question["id"]: question for question in questions}
    difficulty_rank = {"Foundational": -1, "Beginner": 0, "Intermediate": 1, "Advanced": 2}
    ordered: list[str] = []
    for topic in topic_order:
        ordered.extend(sorted(
            by_topic[topic],
            key=lambda question_id: (difficulty_rank.get(question_by_id[question_id]["difficulty"], 99), question_id),
        ))
    return ordered


def resolve_question(question_id: str, question_bank: tuple[dict[str, Any], ...]) -> dict[str, Any] | None:
    """Resolve a bank question or a uniquely identified same-concept retry."""
    question_by_id = {question["id"]: question for question in question_bank}
    if question_id in question_by_id:
        return question_by_id[question_id]
    if ":retry:" not in question_id:
        return None
    source_id = question_id.split(":retry:", 1)[0]
    source = question_by_id.get(source_id)
    if source is None:
        return None
    return {
        **source,
        "id": question_id,
        "difficulty": "Foundational",
    }


def adapt_question_order(
    question_order: list[str],
    current_question_id: str,
    selected_index: int,
    question_bank: tuple[dict[str, Any], ...],
    answered_question_ids: set[str],
    consecutive_correct: int,
) -> tuple[list[str], int]:
    """Adapt within the active topic, transitioning after two consecutive correct answers."""
    question_by_id = {question["id"]: question for question in question_bank}
    current = resolve_question(current_question_id, question_bank)
    if current is None:
        raise ValueError("The active quiz question could not be resolved.")
    question_by_id[current_question_id] = current
    current_index = question_order.index(current_question_id)
    difficulty_rank = {"Foundational": -1, "Beginner": 0, "Intermediate": 1, "Advanced": 2}
    current_rank = difficulty_rank.get(current["difficulty"], 0)
    next_index = current_index + 1
    remaining_same_topic = [
        question_id for question_id in question_order[next_index:]
        if (resolve_question(question_id, question_bank) or {}).get("topic") == current["topic"]
    ]
    unused_same_topic = [
        question for question in question_bank
        if question["topic"] == current["topic"] and question["id"] not in answered_question_ids
    ]

    if selected_index == current["answer"]:
        consecutive_correct += 1
        if consecutive_correct >= 2:
            question_order = [
                question_id for index, question_id in enumerate(question_order)
                if index <= current_index or (resolve_question(question_id, question_bank) or {}).get("topic") != current["topic"]
            ]
            return question_order, 0

        harder = [
            question for question in unused_same_topic
            if difficulty_rank.get(question["difficulty"], 0) > current_rank
        ]
        if harder:
            next_question = min(harder, key=lambda question: (difficulty_rank[question["difficulty"]], question["id"]))
            if next_question["id"] in question_order:
                question_order.remove(next_question["id"])
            question_order.insert(next_index, next_question["id"])
            return question_order, consecutive_correct

        if remaining_same_topic:
            return question_order, consecutive_correct

        follow_up = next((
            question for question in unused_same_topic
            if question["id"] not in question_order
        ), None)
        if follow_up is not None:
            question_order.insert(next_index, follow_up["id"])
        return question_order, consecutive_correct

    consecutive_correct = 0
    easier = [
        question for question in unused_same_topic
        if difficulty_rank.get(question["difficulty"], 0) < current_rank
    ]
    remedial_candidates = easier
    remedial = next(
        (question for question in remedial_candidates if "rem" in question["id"]),
        min(remedial_candidates, key=lambda question: (difficulty_rank.get(question["difficulty"], 0), question["id"]))
        if remedial_candidates else None,
    )
    if remedial is not None:
        if remedial["id"] in question_order:
            question_order.remove(remedial["id"])
        current_index = question_order.index(current_question_id)
        question_order.insert(current_index + 1, remedial["id"])
    else:
        source = next((
            question for question in question_bank
            if question["topic"] == current["topic"] and "rem" in question["id"]
        ), current)
        retry_count = sum(
            question_id.startswith(f"{source['id']}:retry:")
            for question_id in answered_question_ids
        ) + 1
        retry_id = f"{source['id']}:retry:{retry_count}"
        question_order.insert(current_index + 1, retry_id)
    return question_order, consecutive_correct


def evaluate_submission(
    question_ids: list[str],
    submitted_answers: Any,
    questions: tuple[dict[str, Any], ...] = QUESTIONS,
    topics: tuple[str, ...] = TOPICS,
) -> dict[str, Any]:
    """Validate the answer map and calculate a score with topic diagnostics."""
    question_by_id = {question["id"]: question for question in questions}
    for question_id in question_ids:
        resolved = resolve_question(question_id, questions)
        if resolved is not None:
            question_by_id[question_id] = resolved
    if not isinstance(submitted_answers, dict) or not question_ids:
        raise ValueError("Please answer every question before submitting.")
    if len(set(question_ids)) != len(question_ids) or any(question_id not in question_by_id for question_id in question_ids):
        raise ValueError("This quiz contains an invalid question set. Please restart the diagnostic.")

    records: list[dict[str, Any]] = []
    topic_totals: dict[str, dict[str, int]] = {topic: {"correct": 0, "total": 0} for topic in topics}
    for question_id in question_ids:
        question = question_by_id.get(question_id)
        answer = submitted_answers.get(question_id)
        if question is None or not isinstance(answer, int) or isinstance(answer, bool):
            raise ValueError("One or more answers are invalid. Please restart the diagnostic.")
        if answer < 0 or answer >= len(question["options"]):
            raise ValueError("One or more answers are invalid. Please restart the diagnostic.")

        is_correct = answer == question["answer"]
        topic_totals[question["topic"]]["total"] += 1
        topic_totals[question["topic"]]["correct"] += int(is_correct)
        records.append({
            "question_id": question_id,
            "topic": question["topic"],
            "difficulty": question["difficulty"],
            "prompt": question["prompt"],
            "options": list(question["options"]),
            "selected_index": answer,
            "selected_answer": question["options"][answer],
            "correct_answer": question["options"][question["answer"]],
            "is_correct": is_correct,
            "explanation": question["explanation"],
        })

    if set(submitted_answers) != set(question_ids):
        raise ValueError("The answer list did not match this diagnostic. Please restart the quiz.")

    score = sum(record["is_correct"] for record in records)
    topic_results = [
        {"topic": topic, **values, "percent": round(values["correct"] * 100 / values["total"]) if values["total"] else None}
        for topic, values in topic_totals.items()
    ]
    return {"score": score, "total": len(records), "percent": round(score * 100 / len(records)),
            "answers": records, "topics": topic_results}


def init_results_database(database_path: str | Path) -> None:
    """Initialize the shared normalized LearnIQ database."""
    import database as learn_database
    learn_database.init_database(database_path)


def save_result(
    database_path: str | Path,
    student_name: str,
    result: dict[str, Any],
    mode: str = "diagnostic",
    selection_summary: str = "",
    subject: str = "Java Object-Oriented Programming",
) -> str:
    import database as learn_database
    return learn_database.save_quiz_attempt(database_path, student_name, result, mode, selection_summary, subject)


def load_result(database_path: str | Path, result_id: str) -> dict[str, Any] | None:
    import database as learn_database
    return learn_database.load_quiz_attempt(database_path, result_id)


def load_student_history(
    database_path: str | Path,
    student_name: str,
    limit: int = 50,
    subject: str | None = None,
) -> list[dict[str, Any]]:
    import database as learn_database
    return learn_database.load_student_history(database_path, student_name, limit, subject)


def load_completed_learning_tasks(database_path: str | Path, student_name: str) -> set[str]:
    import database as learn_database
    return learn_database.load_completed_learning_tasks(database_path, student_name)


def mark_learning_task_complete(database_path: str | Path, student_name: str, task_id: str) -> None:
    import database as learn_database
    learn_database.mark_learning_task_complete(database_path, student_name, task_id)