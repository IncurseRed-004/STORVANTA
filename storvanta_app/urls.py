from django.contrib.messages.api import success
from django.urls import path,reverse_lazy
from . import views, admin_views, manager_views, staff_views
from django.contrib.auth import views as auth_views
from django.views.generic import TemplateView

urlpatterns = [
    # views.py
    path("", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),

    # admin_views.py
    # User Management
    path('users/', admin_views.user_list, name='user_list'),
    path('users/create/', admin_views.user_create, name='user_create'),
    path('users/<int:pk>/delete/', admin_views.user_delete, name='user_delete'),
    path('user/<int:pk/toggle/', admin_views.user_toggle_active, name='user_toggle_active'),

    #manager_views.py
    # CATEGORY
    path('categories/', manager_views.category_list, name='category_list'),
    path('categories/add/', manager_views.add_category, name='category_create'),
    path('movements/', manager_views.stock_movements, name='stock_movements'),
    path('category_edit/<int:pk>/', manager_views.category_edit, name='category_edit'),

    # SUPPLIER
    path('suppliers/', manager_views.supplier_list, name='supplier_list'),
    path('suppliers/add/', manager_views.supplier_create, name='supplier_create'),
    path('supplier_edit/<int:pk>/', manager_views.supplier_edit, name='supplier_edit'),

    # PRODUCT
    path('products/', manager_views.product_list, name='product_list'),
    path('products/add/', manager_views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', manager_views.product_edit, name='product_edit'),
    path('products/<int:pk>/delete/', manager_views.product_delete, name='product_delete'),

    # PURCHASE
    path('purchases/', manager_views.purchase_list, name='purchase_list'),
    path('purchases/add/', manager_views.purchase_create, name='purchase_create'),
    path("purchases/<int:pk>/", manager_views.purchase_cancel, name='purchase_cancel'),
    path("purchases/export/", manager_views.export_purchases_csv, name='export_purchases_csv'),
    #stock
    path('products/low-stock/export/', manager_views.export_low_stock_csv, name='export_low_stock_csv'),

#     staff_views.py
    # SALES
    path('sales/', staff_views.sales_list, name='sale_list'),
    path('sales/add/', staff_views.sales_create, name='sale_create'),
    path("sales/export/", staff_views.export_sales_csv, name="export_sales_csv"),
    path('sales/<int:pk>/receipt/', staff_views.sale_receipt, name="sale_receipt"),
    path('sales/<int:pk>/', staff_views.sale_cancel, name="sale_cancel"),


    path("password_change/",auth_views.PasswordChangeView.as_view(
        template_name='form.html',
        extra_context={'title':'change password'},
        success_url=reverse_lazy('dashboard'),
        ),
         name='password_change',
    ),


]