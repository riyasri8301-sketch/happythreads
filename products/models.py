from django.db import models

class Product(models.Model):
    CATEGORY_CHOICES = (
        ('T-Shirt', 'T-Shirt'),
        ('Polo', 'Polo'),
        ('Hoodie', 'Hoodie'),
    )
    SIZE_CHOICES = (
        ('S', 'S'),
        ('M', 'M'),
        ('L', 'L'),
        ('XL', 'XL'),
        ('XXL', 'XXL'),
    )
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    size = models.CharField(max_length=5, choices=SIZE_CHOICES)
    color = models.CharField(max_length=30)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.size} - {self.color})"

    @property
    def is_low_stock(self):
        return self.quantity < self.low_stock_threshold

class StockMovement(models.Model):
    TYPE_CHOICES = (
        ('add', 'Add'),
        ('remove', 'Remove'),
        ('sale', 'Sale'),
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity_change = models.IntegerField()
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    reference = models.CharField(max_length=100, blank=True, null=True)
    date = models.DateTimeField(auto_now_add=True)
