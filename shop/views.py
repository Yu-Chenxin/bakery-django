import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Avg, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, ContactForm, RegisterForm, ReviewForm
from .models import Category, ContactMessage, Order, OrderItem, Product, Review


def home(request):
    featured = Product.objects.filter(is_featured=True, available=True)[:4]
    categories = Category.objects.all()
    return render(request, 'shop/home.html', {'featured': featured, 'categories': categories})


def product_list(request):
    products = Product.objects.filter(available=True).select_related('category')
    categories = Category.objects.all()
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()

    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category_slug:
        products = products.filter(category__slug=category_slug)

    return render(request, 'shop/product_list.html', {
        'products': products,
        'categories': categories,
        'query': query,
        'active_category': category_slug,
    })


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, available=True)
    reviews = product.reviews.select_related('user')
    avg_rating = reviews.aggregate(avg=Avg('rating'))['avg']
    return render(request, 'shop/product_detail.html', {
        'product': product,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'review_form': ReviewForm(),
    })


@login_required
@require_POST
def add_review(request, slug):
    product = get_object_or_404(Product, slug=slug)
    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user
        review.save()
        messages.success(request, 'Thank you for your review!')
    else:
        messages.error(request, 'Please choose a rating and write a short comment.')
    return redirect('shop:product_detail', slug=slug)


# ---------- Cart helpers ----------

def _cart_items(cart):
    items = []
    total = Decimal('0.00')
    for product_id, quantity in cart.items():
        try:
            product = Product.objects.filter(pk=int(product_id), available=True).first()
        except (TypeError, ValueError):
            product = None
        if not product:
            continue
        subtotal = product.price * quantity
        total += subtotal
        items.append({'product': product, 'quantity': quantity, 'subtotal': subtotal})
    return items, total


@require_POST
def cart_add(request):
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        payload = request.POST

    product_id = str(payload.get('product_id', '')).strip()
    try:
        quantity = max(1, int(payload.get('quantity', 1)))
    except (TypeError, ValueError):
        quantity = 1

    try:
        product = Product.objects.filter(pk=int(product_id), available=True).first()
    except (TypeError, ValueError):
        product = None

    if not product:
        return JsonResponse({'ok': False, 'message': 'Product not found.'}, status=404)
    if product.stock < 1:
        return JsonResponse({'ok': False, 'message': 'Sorry, this item is sold out.'}, status=400)

    cart = request.session.get('cart', {})
    current = cart.get(product_id, 0)
    new_quantity = min(current + quantity, product.stock)
    cart[product_id] = new_quantity
    request.session['cart'] = cart

    return JsonResponse({
        'ok': True,
        'message': f'{product.name} added to your cart.',
        'cart_count': sum(cart.values()),
        'quantity': new_quantity,
    })


@require_POST
def cart_update(request):
    product_id = str(request.POST.get('product_id', '')).strip()
    try:
        quantity = int(request.POST.get('quantity', 0))
    except (TypeError, ValueError):
        quantity = 0

    cart = request.session.get('cart', {})
    try:
        product = Product.objects.filter(pk=int(product_id)).first()
    except (TypeError, ValueError):
        product = None

    if product and quantity > 0:
        cart[product_id] = min(quantity, product.stock)
    else:
        cart.pop(product_id, None)
    request.session['cart'] = cart
    return redirect('shop:cart_detail')


@require_POST
def cart_remove(request):
    product_id = str(request.POST.get('product_id', '')).strip()
    cart = request.session.get('cart', {})
    cart.pop(product_id, None)
    request.session['cart'] = cart
    return redirect('shop:cart_detail')


def cart_detail(request):
    cart = request.session.get('cart', {})
    items, total = _cart_items(cart)
    return render(request, 'shop/cart.html', {
        'items': items,
        'total': total,
        'cart_count': sum(cart.values()),
    })


# ---------- Checkout & orders ----------

@login_required
def checkout(request):
    cart = request.session.get('cart', {})
    items, total = _cart_items(cart)
    if not items:
        messages.info(request, 'Your cart is empty - add something sweet first!')
        return redirect('shop:product_list')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                for item in items:
                    if item['quantity'] > item['product'].stock:
                        messages.error(request, f"Not enough {item['product'].name} in stock.")
                        return render(request, 'shop/checkout.html', {'form': form, 'items': items, 'total': total})

                order = form.save(commit=False)
                order.user = request.user
                order.total_price = total
                order.save()

                for item in items:
                    OrderItem.objects.create(
                        order=order,
                        product=item['product'],
                        quantity=item['quantity'],
                        price=item['product'].price,
                    )
                    product = item['product']
                    product.stock -= item['quantity']
                    product.save(update_fields=['stock'])

                request.session['cart'] = {}

            messages.success(request, f'Order #{order.pk} placed. We will call you to confirm pickup time.')
            return redirect('shop:order_detail', order_id=order.pk)
    else:
        form = CheckoutForm(initial={'full_name': request.user.get_full_name() or request.user.username})

    return render(request, 'shop/checkout.html', {'form': form, 'items': items, 'total': total})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product')
    return render(request, 'shop/order_list.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    return render(request, 'shop/order_detail.html', {'order': order})


@login_required
def profile(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'shop/profile.html', {
        'order_count': orders.count(),
        'recent_orders': orders[:3],
        'review_count': Review.objects.filter(user=request.user).count(),
    })


# ---------- Contact & auth ----------

def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Thank you! We will reply within one working day.')
            return redirect('shop:contact')
    else:
        form = ContactForm()
    return render(request, 'shop/contact.html', {'form': form})


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Welcome! Your account has been created.')
            return redirect('shop:home')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})
