from django.db import migrations


def seed_products_and_sequences(apps, schema_editor):
    Product = apps.get_model("inventory", "Product")
    SKUSequence = apps.get_model("inventory", "SKUSequence")

    products = [
        ("P001", "Matte Black", "BLK-MT", "M"),
        ("P002", "Jet Black", "BLK-JT", "M"),
        ("P003", "Carbon Fiber", "CBN-FB", "M"),
        ("P004", "Blue Big", "BLU-BG", "M"),
        ("P005", "Blue V2", "BLU-V2", "M"),
        ("P006", "Pink Standard", "PNK-ST", "M"),  # includes Purple Helmet
    ]

    for pid, name, prefix, size in products:
        Product.objects.update_or_create(
            product_id=pid,
            defaults={"name": name, "prefix": prefix, "default_size": size},
        )

    initials = {
        "BLK-MT-M": 17,
        "BLK-JT-M": 5,
        "CBN-FB-M": 3,
        "BLU-BG-M": 4,
        "BLU-V2-M": 1,
        "PNK-ST-M": 3,
    }

    for group, last_serial in initials.items():
        SKUSequence.objects.update_or_create(
            group=group, defaults={"last_serial": last_serial}
        )


def unseed(apps, schema_editor):
    Product = apps.get_model("inventory", "Product")
    SKUSequence = apps.get_model("inventory", "SKUSequence")

    Product.objects.filter(
        product_id__in=["P001", "P002", "P003", "P004", "P005", "P006"]
    ).delete()

    SKUSequence.objects.filter(
        group__in=[
            "BLK-MT-M",
            "BLK-JT-M",
            "CBN-FB-M",
            "BLU-BG-M",
            "BLU-V2-M",
            "PNK-ST-M",
        ]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("inventory", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_products_and_sequences, unseed),
    ]
