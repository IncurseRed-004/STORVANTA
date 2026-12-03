from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.http import require_POST
from django.db.models import Count, F, Sum
from django.db.models.functions import TruncMonth
from datetime import timedelta
from django.utils import timezone

from storvanta_app.models import Product, Purchase, Sale, Category


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username =request.POST.get("username")
        password =request.POST.get("password")
        user = authenticate(request, username = username, password = password)

        if user is not None:
            login(request, user)
            return redirect("dashboard")
        messages.error(request,"Invalid username and/or password.")

    return render(request, "login.html")


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out")
    return redirect("login")

@login_required(login_url="login")
def dashboard(request):
    # 0. Timeframe Filter (30d, 6m, or all)
    range_key = request.GET.get("range", "all")
    sales_qs = Sale.objects.all()
    purchases_qs = Purchase.objects.all()

    if range_key == "30d":
        since = timezone.now() - timedelta(days=30)
        sales_qs = sales_qs.filter(created_at__gte=since)
        purchases_qs = purchases_qs.filter(created_at__gte=since)
    elif range_key == "6m":
        since = timezone.now() - timedelta(days=180)
        sales_qs = sales_qs.filter(created_at__gte=since)
        purchases_qs = purchases_qs.filter(created_at__gte=since)

    # 1. KPI Summary Metrics
    total_products = Product.objects.count()
    low_stock_products = (
        Product.objects.select_related("category")
        .filter(stock_quantity__lte=F("reorder_level"))
        .order_by("stock_quantity")
    )
    low_stock_count = low_stock_products.count()
    total_sales = Sale.objects.aggregate(total=Sum("total_amount"))["total"] or 0
    total_purchases = Purchase.objects.aggregate(total=Sum("total_cost"))["total"] or 0

    # 2. Monthly Sales vs. Purchases (for Chart.js bar/line chart)
    monthly_sales_qs = (
        Sale.objects.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("total_amount"))
        .order_by("month")
    )
    monthly_purchases_qs = (
        Purchase.objects.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("total_cost"))
        .order_by("month")
    )

    sales_by_month = {row["month"]: float(row["total"]) for row in monthly_sales_qs if row["month"]}
    purchases_by_month = {row["month"]: float(row["total"]) for row in monthly_purchases_qs if row["month"]}
    all_months = sorted(set(sales_by_month.keys()) | set(purchases_by_month.keys()))

    month_labels = [m.strftime("%b %Y") if hasattr(m, "strftime") else str(m) for m in all_months]
    sales_series = [sales_by_month.get(m, 0) for m in all_months]
    purchases_series = [purchases_by_month.get(m, 0) for m in all_months]

    # 3. Product Distribution by Category (for Chart.js doughnut chart)
    category_qs = Category.objects.annotate(product_count=Count("products")).order_by("name")
    category_labels = [c.name for c in category_qs]
    category_counts = [c.product_count for c in category_qs]

    # 4. Top 5 Selling Products (by quantity sold)
    top_products_qs = (
        Sale.objects.values("product__name")
        .annotate(total_qty=Sum("quantity"))
        .order_by("-total_qty")[:5]
    )
    top_product_labels = [row["product__name"] for row in top_products_qs]
    top_product_qtys = [row["total_qty"] for row in top_products_qs]

    # 5. Stock Health Breakdown
    in_stock_count = Product.objects.filter(stock_quantity__gt=F("reorder_level")).count()
    low_only_count = Product.objects.filter(stock_quantity__gt=0, stock_quantity__lte=F("reorder_level")).count()
    out_of_stock_count = Product.objects.filter(stock_quantity=0).count()
    stock_health_counts = [in_stock_count, low_only_count, out_of_stock_count]


    context = {
        "range_key": range_key,
        "total_products": total_products,
        "low_stock_count": low_stock_count,
        "low_stock_products": low_stock_products,
        "total_sales": total_sales,
        "total_purchases": total_purchases,
        "month_labels": month_labels,
        "sales_series": sales_series,
        "purchases_series": purchases_series,
        "category_labels": category_labels,
        "category_counts": category_counts,
        "top_product_labels": top_product_labels,
        "top_product_qtys": top_product_qtys,
        "stock_health_counts": stock_health_counts,
    }

    return render(request, "dashboard.html", context)



