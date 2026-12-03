import csv

from django.contrib import messages
from django.db import transaction
from django.http import response
from django.http.response import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from storvanta_app.decorators import sales_or_admin_required
from storvanta_app.forms import SalesForm
from storvanta_app.models import Sale, Product


@sales_or_admin_required
def sales_list(request):
    start_date = request.GET.get('start_date','')
    end_date = request.GET.get('end_date','')
    sales = Sale.objects.select_related('product', 'sold_by').all()

    if start_date:
        sales =sales.filter(created_at__date__gte=start_date)
    if end_date:
        sales =sales.filter(created_at__date__lte=end_date)

    return render(request, "staff/sale_list.html", {
        "sales": sales,
        'start_date': start_date,
        'end_date': end_date,
    })


@sales_or_admin_required
def sales_create(request):
    product_prices ={p.id: str(p.unit_price) for p in Product.objects.all()}


    if request.method == "POST":
        form = SalesForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                sale = form.save(commit=False)

                product = Product.objects.select_for_update().get(pk=sale.product.pk)

                if sale.quantity > product.stock_quantity:
                    messages.error(request, f"Only {product.stock_quantity} units of {product.name} are available.")
                    return render(request, "form.html", {"form": form,
                                                         "title": "Record Sale",
                                                         "product_prices": product_prices,
                                                         })

                sale.sold_by = request.user
                sale.save()

                product.stock_quantity -= sale.quantity
                product.save()

            messages.success(request, f"Sale recorded: {sale.quantity} x {product.name} (Total: ₹{sale.total_amount}).")
            return redirect('sale_list')
    else:
        form = SalesForm()
    return render(request, "form.html", {"form": form, "title": "Record Sale","product_prices": product_prices})


@sales_or_admin_required
@require_POST
def sale_cancel(request,pk):
    with transaction.atomic():
        sale = get_object_or_404(Sale, pk=pk)
        product =Product.objects.select_for_update().get(pk =sale.product.pk)

        product.stock_quantity += sale.quantity
        product.save()
        sale.delete()

    messages.success(request, f"Sale #{pk} cancelled and {sale.quantity} units restored to stock.")
    return redirect("sale_list")



@sales_or_admin_required
def export_sales_csv(request):
    response =HttpResponse(content_type='text/csv')
    response["Content-Disposition"] ='attachment; filename ="sales_report.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID','Product','Customer','Quantity','Total Amount','Date'])

    for s in Sale.objects.select_related('product'):
        writer.writerow([s.id,s.product.name,s.customer_name,s.quantity,s.total_amount,s.created_at])

    return response

@sales_or_admin_required
def sale_receipt(request,pk):
    sale =get_object_or_404(Sale.objects.select_related('product', 'sold_by'),pk=pk)
    return render(request, "staff/sale_receipt.html", {"sale": sale})
