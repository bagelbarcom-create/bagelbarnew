from django.db import migrations, models
from django.db.models import Count


def merge_duplicate_visitors(apps, schema_editor):
    Visitor = apps.get_model("monitoring", "Visitor")
    RequestEvent = apps.get_model("monitoring", "RequestEvent")
    db = schema_editor.connection.alias
    duplicate_ips = (
        Visitor.objects.using(db).values("ip_address")
        .annotate(total=Count("pk")).filter(total__gt=1)
        .values_list("ip_address", flat=True)
    )
    for address in duplicate_ips.iterator():
        rows = list(
            Visitor.objects.using(db).filter(ip_address=address)
            .order_by("first_seen", "pk")
        )
        if len(rows) < 2:
            continue
        primary, duplicates = rows[0], rows[1:]
        duplicate_ids = [row.pk for row in duplicates]
        all_ids = [primary.pk, *duplicate_ids]
        changes = {
            "first_seen": min(row.first_seen for row in rows),
            "last_seen": max(row.last_seen for row in rows),
            "is_enriched": any(row.is_enriched for row in rows),
            "is_threat": any(row.is_threat for row in rows),
        }
        event_count = RequestEvent.objects.using(db).filter(
            visitor_id__in=all_ids
        ).count()
        changes["request_count"] = event_count or sum(
            row.request_count for row in rows
        )
        for field in ("country_code", "country_name", "region", "city", "asn", "isp"):
            changes[field] = next(
                (getattr(row, field) for row in reversed(rows) if getattr(row, field)),
                "",
            )
        scores = [row.abuse_score for row in rows if row.abuse_score >= 0]
        changes["abuse_score"] = scores[-1] if scores else -1
        Visitor.objects.using(db).filter(pk=primary.pk).update(**changes)
        RequestEvent.objects.using(db).filter(visitor_id__in=duplicate_ids).update(
            visitor_id=primary.pk
        )
        Visitor.objects.using(db).filter(pk__in=duplicate_ids).delete()

    # Repair request counts from persisted history where it is available.
    event_counts = (
        RequestEvent.objects.using(db).values("visitor_id")
        .annotate(total=Count("pk"))
    )
    for row in event_counts.iterator():
        Visitor.objects.using(db).filter(pk=row["visitor_id"]).update(
            request_count=row["total"]
        )


class Migration(migrations.Migration):
    dependencies = [("monitoring", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="visitor",
            name="abuse_score",
            field=models.IntegerField(default=-1),
        ),
        migrations.AddField(
            model_name="visitor",
            name="is_threat",
            field=models.BooleanField(default=False),
        ),
        migrations.AlterField(
            model_name="visitor",
            name="country_code",
            field=models.CharField(blank=True, max_length=10),
        ),
        migrations.AlterModelOptions(
            name="visitor",
            options={
                "ordering": ["-last_seen"],
                "verbose_name": "Visitor",
                "verbose_name_plural": "Visitors",
            },
        ),
        migrations.RunPython(merge_duplicate_visitors, migrations.RunPython.noop),
        migrations.RemoveIndex(
            model_name="visitor", name="monitoring__ip_addr_ac60ac_idx"
        ),
        migrations.AlterField(
            model_name="visitor", name="ip_address",
            field=models.GenericIPAddressField(unique=True),
        ),
    ]
