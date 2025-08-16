import csv
from django.core.management.base import BaseCommand, CommandError
from routing.utils.geocode import geocode_location


class Command(BaseCommand):
    help = "Preprocess a raw fuel CSV (with name/address/city/state) into a CSV with lat/lon and price columns for the API."

    def add_arguments(self, parser):
        parser.add_argument("input_csv", type=str, help="Path to input CSV (raw)")
        parser.add_argument("output_csv", type=str, help="Path to output CSV (with lat/lon)")

    def handle(self, *args, **options):
        input_csv = options["input_csv"]
        output_csv = options["output_csv"]

        # Try to auto-detect column names
        with open(input_csv, newline="", encoding="utf-8") as fin, open(
            output_csv, "w", newline="", encoding="utf-8"
        ) as fout:
            reader = csv.DictReader(fin)
            fieldnames = [
                "id",
                "name",
                "latitude",
                "longitude",
                "price",
            ]
            writer = csv.DictWriter(fout, fieldnames=fieldnames)
            writer.writeheader()

            idx = 0
            for row in reader:
                idx += 1
                truckstop_id = row.get("OPIS Truckstop ID") or row.get("id") or str(idx)
                name = row.get("Truckstop Name") or row.get("name") or f"Station {idx}"

                address_parts = [
                    row.get("Address") or row.get("address") or "",
                    row.get("City") or row.get("city") or "",
                    row.get("State") or row.get("state") or "",
                ]
                query = ", ".join([p for p in address_parts if p])

                # Price field variants
                price = row.get("Retail Price") or row.get("price") or row.get("PriceUSD")
                if price is None:
                    # skip rows without price
                    continue
                try:
                    price = float(price)
                except Exception:
                    continue

                coord = geocode_location(query)
                if not coord:
                    # skip if cannot geocode
                    continue

                lat, lon = coord
                writer.writerow(
                    {
                        "id": truckstop_id,
                        "name": name,
                        "latitude": lat,
                        "longitude": lon,
                        "price": price,
                    }
                )

        self.stdout.write(self.style.SUCCESS(f"Wrote processed CSV to {output_csv}"))





