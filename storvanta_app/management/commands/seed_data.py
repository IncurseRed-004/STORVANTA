import datetime
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from storvanta_app.models import Login, Category, Supplier, Product, Purchase, Sale


class Command(BaseCommand):
    help = "Seeds database with initial users, catalog, and multi-month transaction data (idempotent)."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Starting database seeding..."))

        # 1. Users
        users_to_seed = [
            # Admin
            {
                "username": "admin",
                "password": "AdminPassword123!",
                "first_name": "System",
                "last_name": "Admin",
                "email": "admin@storvanta.com",
                "is_staff": True,
                "is_superuser": True,
                "is_manager": False,
                "is_sales_staff": False,
            },
            # Inventory Managers
            {
                "username": "manager_alice",
                "password": "ManagerPass123!",
                "first_name": "Alice",
                "last_name": "Vance",
                "email": "alice.vance@storvanta.com",
                "is_staff": False,
                "is_superuser": False,
                "is_manager": True,
                "is_sales_staff": False,
            },
            {
                "username": "manager_bob",
                "password": "ManagerPass123!",
                "first_name": "Bob",
                "last_name": "Miller",
                "email": "bob.miller@storvanta.com",
                "is_staff": False,
                "is_superuser": False,
                "is_manager": True,
                "is_sales_staff": False,
            },
            {
                "username": "FM_paul",
                "password": "ManagerPass123!",
                "first_name": "Paul",
                "last_name": "Foreman",
                "email": "paul.foreman@storvanta.com",
                "is_staff": False,
                "is_superuser": False,
                "is_manager": True,
                "is_sales_staff": False,
            },
            # Sales Staff
            {
                "username": "sales_carol",
                "password": "SalesPass123!",
                "first_name": "Carol",
                "last_name": "Danvers",
                "email": "carol.danvers@storvanta.com",
                "is_staff": False,
                "is_superuser": False,
                "is_manager": False,
                "is_sales_staff": True,
            },
            {
                "username": "sales_david",
                "password": "SalesPass123!",
                "first_name": "David",
                "last_name": "Kim",
                "email": "david.kim@storvanta.com",
                "is_staff": False,
                "is_superuser": False,
                "is_manager": False,
                "is_sales_staff": True,
            },
            {
                "username": "FS_james",
                "password": "SalesPass123!",
                "first_name": "James",
                "last_name": "Smith",
                "email": "james.smith@storvanta.com",
                "is_staff": False,
                "is_superuser": False,
                "is_manager": False,
                "is_sales_staff": True,
            },
        ]

        seeded_users = {}
        for udata in users_to_seed:
            username = udata["username"]
            user, created = Login.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": udata["first_name"],
                    "last_name": udata["last_name"],
                    "email": udata["email"],
                    "is_staff": udata["is_staff"],
                    "is_superuser": udata["is_superuser"],
                    "is_manager": udata["is_manager"],
                    "is_sales_staff": udata["is_sales_staff"],
                }
            )
            # Ensure password is properly set and hashed
            user.set_password(udata["password"])
            user.first_name = udata["first_name"]
            user.last_name = udata["last_name"]
            user.email = udata["email"]
            user.is_staff = udata["is_staff"]
            user.is_superuser = udata["is_superuser"]
            user.is_manager = udata["is_manager"]
            user.is_sales_staff = udata["is_sales_staff"]
            user.save()
            seeded_users[username] = user
            status_text = "Created" if created else "Updated"
            self.stdout.write(f"  [{status_text}] User: {user.username} ({user.role_name})")

        # 2. Categories
        categories_data = [
            ("Peripherals", "Computer mice, keyboards, webcams, and accessories."),
            ("Electronics", "Monitors, laptops, and audiovisual hardware."),
            ("Networking", "Routers, switches, access points, and network cabling."),
            ("Storage Devices", "Solid-state drives, external hard drives, and flash memory."),
            ("Office Supplies", "Ergonomic furniture, paper supplies, and office desk accessories."),
        ]
        seeded_categories = {}
        for name, desc in categories_data:
            cat, created = Category.objects.get_or_create(
                name=name,
                defaults={"description": desc}
            )
            seeded_categories[name] = cat
            status_text = "Created" if created else "Exists"
            self.stdout.write(f"  [{status_text}] Category: {cat.name}")

        # 3. Suppliers
        suppliers_data = [
            ("TechGiant Supplies", "+1-800-555-0101", "sales@techgiant.com", "100 Silicon Blvd, San Jose, CA"),
            ("Apex Components", "+1-800-555-0102", "orders@apexcomp.com", "250 Industrial Parkway, Austin, TX"),
            ("BlueWave Logistics", "+1-800-555-0103", "contact@bluewave.com", "40 Port Road, Seattle, WA"),
        ]
        seeded_suppliers = {}
        for name, phone, email, addr in suppliers_data:
            sup, created = Supplier.objects.get_or_create(
                name=name,
                defaults={"phone": phone, "email": email, "address": addr}
            )
            seeded_suppliers[name] = sup
            status_text = "Created" if created else "Exists"
            self.stdout.write(f"  [{status_text}] Supplier: {sup.name}")

        # 4. Products (including at least 2 low-stock / out-of-stock items)
        products_data = [
            {
                "sku": "KB-RGB-001",
                "name": "Mechanical Gaming Keyboard RGB",
                "category": seeded_categories["Peripherals"],
                "supplier": seeded_suppliers["TechGiant Supplies"],
                "unit_price": Decimal("89.99"),
                "stock_quantity": 42,
                "reorder_level": 10,
            },
            {
                "sku": "MOU-WL-002",
                "name": "Wireless Ergonomic Mouse",
                "category": seeded_categories["Peripherals"],
                "supplier": seeded_suppliers["TechGiant Supplies"],
                "unit_price": Decimal("34.50"),
                "stock_quantity": 65,
                "reorder_level": 15,
            },
            {
                "sku": "MON-4K-003",
                "name": "27-inch 4K UHD IPS Monitor",
                "category": seeded_categories["Electronics"],
                "supplier": seeded_suppliers["Apex Components"],
                "unit_price": Decimal("329.00"),
                "stock_quantity": 18,
                "reorder_level": 5,
            },
            {
                "sku": "NET-CAB-004",
                "name": "Cat 6 Ethernet Patch Cable (10m)",
                "category": seeded_categories["Networking"],
                "supplier": seeded_suppliers["BlueWave Logistics"],
                "unit_price": Decimal("12.99"),
                "stock_quantity": 90,
                "reorder_level": 20,
            },
            {
                "sku": "OFF-CHR-005",
                "name": "Executive Mesh Office Chair",
                "category": seeded_categories["Office Supplies"],
                "supplier": seeded_suppliers["Apex Components"],
                "unit_price": Decimal("185.00"),
                "stock_quantity": 14,
                "reorder_level": 5,
            },
            # Low stock items:
            {
                "sku": "SSD-NVME-006",
                "name": "1TB NVMe PCIe 4.0 Internal SSD",
                "category": seeded_categories["Storage Devices"],
                "supplier": seeded_suppliers["TechGiant Supplies"],
                "unit_price": Decimal("94.99"),
                "stock_quantity": 3,  # <= reorder_level 10 (LOW STOCK ALERT)
                "reorder_level": 10,
            },
            {
                "sku": "NET-RTR-007",
                "name": "Wi-Fi 6 Dual-Band Gigabit Router",
                "category": seeded_categories["Networking"],
                "supplier": seeded_suppliers["BlueWave Logistics"],
                "unit_price": Decimal("119.50"),
                "stock_quantity": 0,  # <= reorder_level 8 (OUT OF STOCK ALERT)
                "reorder_level": 8,
            },
            {
                "sku": "HUB-USBC-008",
                "name": "7-in-1 USB-C Multiport Adapter",
                "category": seeded_categories["Peripherals"],
                "supplier": seeded_suppliers["TechGiant Supplies"],
                "unit_price": Decimal("45.00"),
                "stock_quantity": 2,  # <= reorder_level 5 (LOW STOCK ALERT)
                "reorder_level": 5,
            },
        ]

        seeded_products = {}
        for pdata in products_data:
            sku = pdata["sku"]
            prod, created = Product.objects.get_or_create(
                sku=sku,
                defaults=pdata
            )
            if not created:
                for k, v in pdata.items():
                    setattr(prod, k, v)
                prod.save()
            seeded_products[sku] = prod
            status_text = "Created" if created else "Updated"
            low_tag = " [LOW STOCK]" if prod.is_low_stock else ""
            self.stdout.write(f"  [{status_text}] Product: {prod.sku} - {prod.name} (Stock: {prod.stock_quantity}){low_tag}")

        # 5. Multi-Month Purchases and Sales
        # Spanning multiple months (June 2026 - November 2026) for rich Chart.js visuals
        mgr1 = seeded_users["manager_alice"]
        mgr2 = seeded_users["manager_bob"]
        staff1 = seeded_users["sales_carol"]
        staff2 = seeded_users["sales_david"]

        now = timezone.now()
        # Monthly timeline configurations (month offsets from now: 5, 4, 3, 2, 1, 0 months ago)
        # Assuming current month is November 2026
        monthly_transactions = [
            {
                "month_date": datetime.datetime(2026, 6, 15, 10, 30, tzinfo=datetime.timezone.utc),
                "purchases": [
                    {"product": seeded_products["KB-RGB-001"], "qty": 30, "cost": Decimal("55.00"), "by": mgr1},
                    {"product": seeded_products["MOU-WL-002"], "qty": 50, "cost": Decimal("20.00"), "by": mgr2},
                    {"product": seeded_products["MON-4K-003"], "qty": 15, "cost": Decimal("220.00"), "by": mgr1},
                ],
                "sales": [
                    {"product": seeded_products["KB-RGB-001"], "cust": "Nexora Tech", "qty": 10, "price": Decimal("89.99"), "by": staff1},
                    {"product": seeded_products["MOU-WL-002"], "cust": "Apex Systems", "qty": 15, "price": Decimal("34.50"), "by": staff2},
                    {"product": seeded_products["MON-4K-003"], "cust": "Studio Eleven", "qty": 4, "price": Decimal("329.00"), "by": staff1},
                ],
            },
            {
                "month_date": datetime.datetime(2026, 7, 18, 14, 0, tzinfo=datetime.timezone.utc),
                "purchases": [
                    {"product": seeded_products["NET-CAB-004"], "qty": 60, "cost": Decimal("7.00"), "by": mgr1},
                    {"product": seeded_products["OFF-CHR-005"], "qty": 10, "cost": Decimal("120.00"), "by": mgr2},
                    {"product": seeded_products["SSD-NVME-006"], "qty": 20, "cost": Decimal("65.00"), "by": mgr1},
                ],
                "sales": [
                    {"product": seeded_products["NET-CAB-004"], "cust": "CyberCloud LLC", "qty": 25, "price": Decimal("12.99"), "by": staff1},
                    {"product": seeded_products["OFF-CHR-005"], "cust": "FinTech Hub", "qty": 5, "price": Decimal("185.00"), "by": staff2},
                    {"product": seeded_products["SSD-NVME-006"], "cust": "Quantum Labs", "qty": 8, "price": Decimal("94.99"), "by": staff2},
                ],
            },
            {
                "month_date": datetime.datetime(2026, 8, 12, 11, 15, tzinfo=datetime.timezone.utc),
                "purchases": [
                    {"product": seeded_products["KB-RGB-001"], "qty": 25, "cost": Decimal("56.00"), "by": mgr2},
                    {"product": seeded_products["NET-RTR-007"], "qty": 15, "cost": Decimal("80.00"), "by": mgr1},
                    {"product": seeded_products["HUB-USBC-008"], "qty": 20, "cost": Decimal("28.00"), "by": mgr2},
                ],
                "sales": [
                    {"product": seeded_products["KB-RGB-001"], "cust": "Acme Corp", "qty": 12, "price": Decimal("89.99"), "by": staff1},
                    {"product": seeded_products["NET-RTR-007"], "cust": "OmniMedia", "qty": 7, "price": Decimal("119.50"), "by": staff2},
                    {"product": seeded_products["HUB-USBC-008"], "cust": "DesignWorks", "qty": 9, "price": Decimal("45.00"), "by": staff1},
                ],
            },
            {
                "month_date": datetime.datetime(2026, 9, 20, 16, 45, tzinfo=datetime.timezone.utc),
                "purchases": [
                    {"product": seeded_products["MON-4K-003"], "qty": 12, "cost": Decimal("225.00"), "by": mgr1},
                    {"product": seeded_products["SSD-NVME-006"], "qty": 15, "cost": Decimal("64.00"), "by": mgr2},
                    {"product": seeded_products["MOU-WL-002"], "qty": 40, "cost": Decimal("21.00"), "by": mgr1},
                ],
                "sales": [
                    {"product": seeded_products["MON-4K-003"], "cust": "Vertex Media", "qty": 6, "price": Decimal("329.00"), "by": staff2},
                    {"product": seeded_products["SSD-NVME-006"], "cust": "DataCore Inc", "qty": 12, "price": Decimal("94.99"), "by": staff1},
                    {"product": seeded_products["MOU-WL-002"], "cust": "Global Logistics", "qty": 20, "price": Decimal("34.50"), "by": staff2},
                ],
            },
            {
                "month_date": datetime.datetime(2026, 10, 14, 9, 30, tzinfo=datetime.timezone.utc),
                "purchases": [
                    {"product": seeded_products["OFF-CHR-005"], "qty": 12, "cost": Decimal("122.00"), "by": mgr2},
                    {"product": seeded_products["NET-CAB-004"], "qty": 50, "cost": Decimal("7.20"), "by": mgr1},
                    {"product": seeded_products["NET-RTR-007"], "qty": 10, "cost": Decimal("82.00"), "by": mgr2},
                ],
                "sales": [
                    {"product": seeded_products["OFF-CHR-005"], "cust": "Alpha Innovations", "qty": 4, "price": Decimal("185.00"), "by": staff1},
                    {"product": seeded_products["NET-CAB-004"], "cust": "NetPro Solutions", "qty": 30, "price": Decimal("12.99"), "by": staff2},
                    {"product": seeded_products["NET-RTR-007"], "cust": "Sigma Networks", "qty": 8, "price": Decimal("119.50"), "by": staff1},
                ],
            },
            {
                "month_date": datetime.datetime(2026, 11, 10, 13, 0, tzinfo=datetime.timezone.utc),
                "purchases": [
                    {"product": seeded_products["KB-RGB-001"], "qty": 15, "cost": Decimal("57.00"), "by": mgr1},
                    {"product": seeded_products["HUB-USBC-008"], "qty": 10, "cost": Decimal("29.00"), "by": mgr2},
                ],
                "sales": [
                    {"product": seeded_products["KB-RGB-001"], "cust": "RedStone Media", "qty": 6, "price": Decimal("89.99"), "by": staff2},
                    {"product": seeded_products["HUB-USBC-008"], "cust": "Beacon Creatives", "qty": 5, "price": Decimal("45.00"), "by": staff1},
                    {"product": seeded_products["SSD-NVME-006"], "cust": "CloudSync", "qty": 4, "price": Decimal("94.99"), "by": staff2},
                    {"product": seeded_products["NET-RTR-007"], "cust": "Vanguard Security", "qty": 2, "price": Decimal("119.50"), "by": staff1},
                ],
            },
        ]

        total_purchases_created = 0
        total_sales_created = 0

        for batch in monthly_transactions:
            tx_date = batch["month_date"]

            # Purchases
            for pinfo in batch["purchases"]:
                prod = pinfo["product"]
                supplier = prod.supplier
                qty = pinfo["qty"]
                cost = pinfo["cost"]
                user = pinfo["by"]

                purchase, created = Purchase.objects.get_or_create(
                    product=prod,
                    supplier=supplier,
                    quantity=qty,
                    unit_cost=cost,
                    purchased_by=user,
                    defaults={"total_cost": Decimal(qty) * cost}
                )
                Purchase.objects.filter(pk=purchase.pk).update(created_at=tx_date)
                if created:
                    total_purchases_created += 1

            # Sales
            for sinfo in batch["sales"]:
                prod = sinfo["product"]
                cust = sinfo["cust"]
                qty = sinfo["qty"]
                price = sinfo["price"]
                user = sinfo["by"]

                sale, created = Sale.objects.get_or_create(
                    product=prod,
                    customer_name=cust,
                    quantity=qty,
                    unit_price=price,
                    sold_by=user,
                    defaults={"total_amount": Decimal(qty) * price}
                )
                Sale.objects.filter(pk=sale.pk).update(created_at=tx_date)
                if created:
                    total_sales_created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Seeding completed successfully! Created/verified {total_purchases_created} purchases and {total_sales_created} sales across 6 months."
        ))

