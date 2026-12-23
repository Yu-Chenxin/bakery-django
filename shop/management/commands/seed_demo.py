from django.core.management.base import BaseCommand

from shop.models import Category, Product

DATA = [
    ('Breads', 'breads', [
        ('Sourdough Loaf', 'sourdough-loaf', 32, 12, 'Naturally leavened for 24 hours: crackly crust and a soft, open crumb.', True),
        ('Classic Baguette', 'classic-baguette', 18, 20, 'Thin crispy crust, light airy inside. Baked twice a day.', False),
        ('Whole Wheat Loaf', 'whole-wheat-loaf', 26, 10, 'Stone-milled whole wheat with a touch of local honey.', False),
    ]),
    ('Cakes', 'cakes', [
        ('Dark Chocolate Cake', 'dark-chocolate-cake', 88, 6, 'Six-inch cake, 70% cocoa ganache, best shared with three friends.', True),
        ('Strawberry Cream Cake', 'strawberry-cream-cake', 108, 5, 'Fresh strawberries, whipped cream and a light sponge base.', True),
        ('Basque Cheesecake', 'basque-cheesecake', 68, 8, 'Burnt top, creamy centre. Gluten free.', False),
    ]),
    ('Pastries', 'pastries', [
        ('Butter Croissant', 'butter-croissant', 12, 30, 'Laminated with French butter, baked until golden.', True),
        ('Cinnamon Roll', 'cinnamon-roll', 16, 18, 'Soft dough, cinnamon sugar and a cream cheese glaze.', False),
        ('Matcha Roll', 'matcha-roll', 45, 6, 'Uji matcha sponge with light cream. Not too sweet.', False),
    ]),
]


class Command(BaseCommand):
    help = 'Create demo categories and products for the bakery site'

    def handle(self, *args, **options):
        for category_name, category_slug, items in DATA:
            category, _ = Category.objects.get_or_create(name=category_name, slug=category_slug)
            for name, slug, price, stock, description, featured in items:
                Product.objects.get_or_create(
                    slug=slug,
                    defaults={
                        'category': category,
                        'image': 'products/%s.jpg' % slug,
                        'name': name,
                        'price': price,
                        'stock': stock,
                        'description': description,
                        'is_featured': featured,
                    },
                )
        self.stdout.write(self.style.SUCCESS('Demo data ready. Open /admin/ to edit products.'))
