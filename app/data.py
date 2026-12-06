from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    id: int
    name: str
    category: str
    price: float


CATEGORIES = ["Books", "Electronics", "Home", "Sports"]

ITEMS: list[Item] = [
    Item(1, "Wireless Mouse", "Electronics", 25.00),
    Item(2, "Mechanical Keyboard", "Electronics", 89.99),
    Item(3, "USB-C Hub", "Electronics", 40.00),
    Item(4, "Noise Cancelling Headphones", "Electronics", 199.00),
    Item(5, "27-inch Monitor", "Electronics", 250.00),
    Item(6, "Python Testing Handbook", "Books", 35.50),
    Item(7, "Clean Code Companion", "Books", 29.99),
    Item(8, "The Pragmatic Tester", "Books", 45.00),
    Item(9, "Learning Docker", "Books", 50.00),
    Item(10, "Desk Lamp", "Home", 32.00),
    Item(11, "Coffee Grinder", "Home", 60.00),
    Item(12, "Ceramic Mug Set", "Home", 18.75),
    Item(13, "Office Chair", "Home", 150.00),
    Item(14, "Plant Pot", "Home", 12.00),
    Item(15, "Yoga Mat", "Sports", 22.00),
    Item(16, "Adjustable Dumbbells", "Sports", 120.00),
    Item(17, "Running Shoes", "Sports", 100.00),
    Item(18, "Water Bottle", "Sports", 15.00),
    Item(19, "Jump Rope", "Sports", 9.99),
    Item(20, "Tennis Racket", "Sports", 75.00),
]
