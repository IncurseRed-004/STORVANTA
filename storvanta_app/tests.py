import datetime
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from storvanta_app.forms import UserRegistration, CategoryForm, SupplierForm, ProductForm, PurchaseForm, SalesForm
from storvanta_app.models import Login, Category, Supplier, Product, Purchase, Sale


class AuthenticationAndRBACTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = Login.objects.create_user(
            username="admin_user",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )
        self.manager_user = Login.objects.create_user(
            username="manager_user",
            password="ManagerPass123!",
            is_manager=True,
        )
        self.sales_user = Login.objects.create_user(
            username="sales_user",
            password="SalesPass123!",
            is_sales_staff=True,
        )
        self.regular_user = Login.objects.create_user(
            username="regular_user",
            password="UserPass123!",
        )

    def test_user_role_names_and_str(self):
        self.assertEqual(self.admin_user.role_name, "Admin")
        self.assertEqual(str(self.admin_user), "admin_user (Admin)")

        self.assertEqual(self.manager_user.role_name, "Inventory Manager")
        self.assertEqual(str(self.manager_user), "manager_user (Inventory Manager)")

        self.assertEqual(self.sales_user.role_name, "Sales Staff")
        self.assertEqual(str(self.sales_user), "sales_user (Sales Staff)")

        self.assertEqual(self.regular_user.role_name, "User")
        self.assertEqual(str(self.regular_user), "regular_user (User)")

    def test_login_view_get(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "login.html")

    def test_login_successful_and_redirect(self):
        response = self.client.post(reverse("login"), {
            "username": "manager_user",
            "password": "ManagerPass123!",
        })
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue("_auth_user_id" in self.client.session)

    def test_login_invalid_credentials(self):
        response = self.client.post(reverse("login"), {
            "username": "manager_user",
            "password": "WrongPassword!",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "login.html")
        self.assertFalse("_auth_user_id" in self.client.session)

    def test_already_authenticated_redirects_from_login(self):
        self.client.force_login(self.manager_user)
        response = self.client.get(reverse("login"))
        self.assertRedirects(response, reverse("dashboard"))

    def test_logout_view_post_required(self):
        self.client.force_login(self.manager_user)
        # GET should be rejected with 405 Method Not Allowed
        get_response = self.client.get(reverse("logout"))
        self.assertEqual(get_response.status_code, 405)

        # POST should successfully log out and redirect to login
        post_response = self.client.post(reverse("logout"))
        self.assertRedirects(post_response, reverse("login"))
        self.assertFalse("_auth_user_id" in self.client.session)

    def test_unauthenticated_access_redirects_to_login(self):
        protected_urls = [
            reverse("dashboard"),
            reverse("user_list"),
            reverse("category_list"),
            reverse("supplier_list"),
            reverse("product_list"),
            reverse("purchase_list"),
            reverse("sale_list"),
        ]
        for url in protected_urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("login"), response.url)

    def test_admin_access_permissions(self):
        self.client.force_login(self.admin_user)
        for url_name in ["user_list", "category_list", "supplier_list", "product_list", "purchase_list", "sale_list", "dashboard"]:
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200, f"Admin failed accessing {url_name}")

    def test_manager_access_permissions(self):
        self.client.force_login(self.manager_user)
        allowed = ["category_list", "supplier_list", "product_list", "purchase_list", "dashboard"]
        for url_name in allowed:
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200, f"Manager could not access {url_name}")

        # Blocked from admin and sales pages
        blocked = ["user_list", "sale_list"]
        for url_name in blocked:
            response = self.client.get(reverse(url_name))
            self.assertRedirects(response, reverse("dashboard"))

    def test_sales_staff_access_permissions(self):
        self.client.force_login(self.sales_user)
        allowed = ["product_list", "sale_list", "sale_create", "dashboard"]
        for url_name in allowed:
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200, f"Sales staff could not access {url_name}")

        # Blocked from manager and admin pages
        blocked = ["user_list", "category_list", "supplier_list", "product_create", "purchase_list"]
        for url_name in blocked:
            response = self.client.get(reverse(url_name))
            self.assertRedirects(response, reverse("dashboard"))

    def test_admin_user_create_and_delete(self):
        self.client.force_login(self.admin_user)

        # Create user via admin view
        post_data = {
            "username": "new_staff_member",
            "first_name": "New",
            "last_name": "Staff",
            "email": "staff@example.com",
            "password1": "ComplexP@ssw0rd123!",
            "password2": "ComplexP@ssw0rd123!",
            "role": "staff",
        }
        res = self.client.post(reverse("user_create"), post_data)
        self.assertRedirects(res, reverse("user_list"))

        created = Login.objects.get(username="new_staff_member")
        self.assertTrue(created.is_sales_staff)
        self.assertFalse(created.is_manager)
        self.assertEqual(created.role_name, "Sales Staff")

        # Admin cannot delete themselves
        self_del_res = self.client.post(reverse("user_delete", kwargs={"pk": self.admin_user.pk}))
        self.assertRedirects(self_del_res, reverse("user_list"))
        self.assertTrue(Login.objects.filter(pk=self.admin_user.pk).exists())

        # Admin can delete other users
        del_res = self.client.post(reverse("user_delete", kwargs={"pk": created.pk}))
        self.assertRedirects(del_res, reverse("user_list"))
        self.assertFalse(Login.objects.filter(pk=created.pk).exists())


class CatalogCRUDTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.manager = Login.objects.create_user(
            username="manager1",
            password="ManagerPass123!",
            is_manager=True,
        )
        self.client.force_login(self.manager)
        self.category = Category.objects.create(name="Storage", description="Storage devices")
        self.supplier = Supplier.objects.create(name="TechCorp", phone="1234567890", email="tech@example.com")

    def test_create_category_via_view(self):
        res = self.client.post(reverse("category_create"), {
            "name": "Displays",
            "description": "Monitors and screens",
        })
        self.assertRedirects(res, reverse("category_list"))
        self.assertTrue(Category.objects.filter(name="Displays").exists())

    def test_category_duplicate_rejected(self):
        form = CategoryForm(data={"name": "Storage", "description": "Duplicate test"})
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_create_supplier_via_view(self):
        res = self.client.post(reverse("supplier_create"), {
            "name": "Parts Ltd",
            "phone": "9876543210",
            "email": "parts@example.com",
            "address": "123 Industrial Way",
        })
        self.assertRedirects(res, reverse("supplier_list"))
        self.assertTrue(Supplier.objects.filter(name="Parts Ltd").exists())

    def test_create_product_via_view(self):
        res = self.client.post(reverse("product_create"), {
            "category": self.category.pk,
            "supplier": self.supplier.pk,
            "name": "NVMe SSD 1TB",
            "sku": "SSD-1001",
            "unit_price": "79.99",
            "stock_quantity": 25,
            "reorder_level": 5,
        })
        self.assertRedirects(res, reverse("product_list"))
        prod = Product.objects.get(sku="SSD-1001")
        self.assertEqual(prod.name, "NVMe SSD 1TB")
        self.assertEqual(prod.stock_quantity, 25)
        self.assertEqual(str(prod), "NVMe SSD 1TB (SSD-1001)")
        self.assertFalse(prod.is_low_stock)

    def test_product_low_stock_property(self):
        low_prod = Product.objects.create(
            category=self.category,
            supplier=self.supplier,
            name="USB Flash Drive",
            sku="USB-2002",
            unit_price=Decimal("9.99"),
            stock_quantity=3,
            reorder_level=5,
        )
        self.assertTrue(low_prod.is_low_stock)

        out_prod = Product.objects.create(
            category=self.category,
            supplier=self.supplier,
            name="External HDD 2TB",
            sku="HDD-3003",
            unit_price=Decimal("59.99"),
            stock_quantity=0,
            reorder_level=5,
        )
        self.assertTrue(out_prod.is_low_stock)

    def test_edit_and_delete_product(self):
        prod = Product.objects.create(
            category=self.category,
            supplier=self.supplier,
            name="Old Model Mouse",
            sku="MOU-1111",
            unit_price=Decimal("15.00"),
            stock_quantity=10,
            reorder_level=2,
        )
        # Edit
        edit_res = self.client.post(reverse("product_edit", kwargs={"pk": prod.pk}), {
            "category": self.category.pk,
            "supplier": self.supplier.pk,
            "name": "Ergonomic Mouse",
            "sku": "MOU-1111",
            "unit_price": "22.50",
            "stock_quantity": 12,
            "reorder_level": 3,
        })
        self.assertRedirects(edit_res, reverse("product_list"))
        prod.refresh_from_db()
        self.assertEqual(prod.name, "Ergonomic Mouse")
        self.assertEqual(prod.unit_price, Decimal("22.50"))

        # Delete
        del_res = self.client.post(reverse("product_delete", kwargs={"pk": prod.pk}))
        self.assertRedirects(del_res, reverse("product_list"))
        self.assertFalse(Product.objects.filter(pk=prod.pk).exists())


class InventoryTransactionTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.manager = Login.objects.create_user(
            username="manager_stock",
            password="Password123!",
            is_manager=True,
        )
        self.sales_staff = Login.objects.create_user(
            username="sales_stock",
            password="Password123!",
            is_sales_staff=True,
        )
        self.category = Category.objects.create(name="Keyboards")
        self.supplier = Supplier.objects.create(name="KeyTech", phone="5551234")
        self.product = Product.objects.create(
            category=self.category,
            supplier=self.supplier,
            name="Mechanical Keyboard RGB",
            sku="KB-RGB-01",
            unit_price=Decimal("80.00"),
            stock_quantity=10,
            reorder_level=5,
        )

    def test_atomic_purchase_updates_stock_and_calculates_total(self):
        self.client.force_login(self.manager)

        res = self.client.post(reverse("purchase_create"), {
            "product": self.product.pk,
            "supplier": self.supplier.pk,
            "quantity": 15,
            "unit_cost": "50.00",
        })
        self.assertRedirects(res, reverse("purchase_list"))

        # Verify stock increment
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 25)

        # Verify purchase record
        purchase = Purchase.objects.latest("created_at")
        self.assertEqual(purchase.quantity, 15)
        self.assertEqual(purchase.unit_cost, Decimal("50.00"))
        self.assertEqual(purchase.total_cost, Decimal("750.00"))
        self.assertEqual(purchase.purchased_by, self.manager)
        self.assertEqual(str(purchase), f"Purchase #{purchase.id} - Mechanical Keyboard RGB (+15)")

    def test_atomic_sale_updates_stock_and_calculates_total(self):
        self.client.force_login(self.sales_staff)

        res = self.client.post(reverse("sale_create"), {
            "product": self.product.pk,
            "customer_name": "John Doe",
            "quantity": 4,
            "unit_price": "80.00",
        })
        self.assertRedirects(res, reverse("sale_list"))

        # Verify stock decrement (10 - 4 = 6)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 6)

        # Verify sale record
        sale = Sale.objects.latest("created_at")
        self.assertEqual(sale.quantity, 4)
        self.assertEqual(sale.unit_price, Decimal("80.00"))
        self.assertEqual(sale.total_amount, Decimal("320.00"))
        self.assertEqual(sale.sold_by, self.sales_staff)
        self.assertEqual(str(sale), f"Sale #{sale.id} - Mechanical Keyboard RGB (-4)")

    def test_sale_blocks_overselling_in_form(self):
        self.client.force_login(self.sales_staff)

        # Attempt to sell 15 units when only 10 in stock
        form = SalesForm(data={
            "product": self.product.pk,
            "customer_name": "Bulk Buyer",
            "quantity": 15,
            "unit_price": "80.00",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)
        self.assertIn("Not enough stock for Mechanical Keyboard RGB. Only 10 left.", form.errors["__all__"][0])

        # Post via view should not create sale or decrease stock
        res = self.client.post(reverse("sale_create"), {
            "product": self.product.pk,
            "customer_name": "Bulk Buyer",
            "quantity": 15,
            "unit_price": "80.00",
        })
        self.assertEqual(res.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 10)
        self.assertEqual(Sale.objects.count(), 0)

    def test_sale_blocks_overselling_inside_atomic_transaction(self):
        # Test the atomic view-level check when quantity > stock_quantity
        self.client.force_login(self.sales_staff)
        # Drop stock to 2
        self.product.stock_quantity = 2
        self.product.save()

        # Submit sale for 5
        res = self.client.post(reverse("sale_create"), {
            "product": self.product.pk,
            "customer_name": "Buyer",
            "quantity": 5,
            "unit_price": "80.00",
        })
        self.assertEqual(res.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 2)
        self.assertEqual(Sale.objects.count(), 0)

    def test_protected_product_cannot_be_deleted_if_it_has_purchases(self):
        self.client.force_login(self.manager)
        Purchase.objects.create(
            product=self.product,
            supplier=self.supplier,
            quantity=5,
            unit_cost=Decimal("45.00"),
            purchased_by=self.manager,
        )
        res = self.client.post(reverse("product_delete", kwargs={"pk": self.product.pk}))
        self.assertRedirects(res, reverse("product_list"))
        # Product still exists because delete caught ProtectedError
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())


class DashboardAnalyticsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.manager = Login.objects.create_user(
            username="manager_dash",
            password="Password123!",
            is_manager=True,
        )
        self.sales_staff = Login.objects.create_user(
            username="sales_dash",
            password="Password123!",
            is_sales_staff=True,
        )
        self.client.force_login(self.manager)

        self.cat1 = Category.objects.create(name="Audio")
        self.cat2 = Category.objects.create(name="Cables")
        self.supplier = Supplier.objects.create(name="Sound Supply", phone="1234567")

        # 1 regular in-stock product, 1 low-stock product, 1 out-of-stock product
        self.prod_ok = Product.objects.create(
            category=self.cat1,
            supplier=self.supplier,
            name="Headphones Pro",
            sku="AUD-01",
            unit_price=Decimal("100.00"),
            stock_quantity=30,
            reorder_level=10,
        )
        self.prod_low = Product.objects.create(
            category=self.cat1,
            supplier=self.supplier,
            name="Wireless Earbuds",
            sku="AUD-02",
            unit_price=Decimal("50.00"),
            stock_quantity=4,
            reorder_level=5,
        )
        self.prod_out = Product.objects.create(
            category=self.cat2,
            supplier=self.supplier,
            name="HDMI 2.1 Cable",
            sku="CAB-01",
            unit_price=Decimal("15.00"),
            stock_quantity=0,
            reorder_level=5,
        )

        # Create purchases and sales
        self.p1 = Purchase.objects.create(
            product=self.prod_ok,
            supplier=self.supplier,
            quantity=10,
            unit_cost=Decimal("60.00"),
            purchased_by=self.manager,
        )
        self.s1 = Sale.objects.create(
            product=self.prod_ok,
            customer_name="Customer 1",
            quantity=2,
            unit_price=Decimal("100.00"),
            sold_by=self.sales_staff,
        )

    def test_dashboard_empty_metrics(self):
        # Empty all purchases and sales to test empty dashboard render
        Purchase.objects.all().delete()
        Sale.objects.all().delete()

        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["total_products"], 3)
        self.assertEqual(res.context["low_stock_count"], 2)  # prod_low + prod_out
        self.assertEqual(res.context["total_sales"], 0)
        self.assertEqual(res.context["total_purchases"], 0)
        self.assertEqual(res.context["month_labels"], [])
        self.assertEqual(res.context["sales_series"], [])
        self.assertEqual(res.context["purchases_series"], [])

    def test_dashboard_populated_metrics_and_context(self):
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)

        # KPI Metrics
        self.assertEqual(res.context["total_products"], 3)
        self.assertEqual(res.context["low_stock_count"], 2)
        low_stock_pks = [p.pk for p in res.context["low_stock_products"]]
        self.assertIn(self.prod_low.pk, low_stock_pks)
        self.assertIn(self.prod_out.pk, low_stock_pks)
        self.assertNotIn(self.prod_ok.pk, low_stock_pks)

        self.assertEqual(res.context["total_sales"], Decimal("200.00"))
        self.assertEqual(res.context["total_purchases"], Decimal("600.00"))

        # Chart.js monthly data
        current_month_label = timezone.now().strftime("%b %Y")
        self.assertIn(current_month_label, res.context["month_labels"])
        self.assertIn(200.0, res.context["sales_series"])
        self.assertIn(600.0, res.context["purchases_series"])

        # Category distribution
        self.assertEqual(res.context["category_labels"], ["Audio", "Cables"])
        self.assertEqual(res.context["category_counts"], [2, 1])
