from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from parks.models import Facility, Lodging, Park, ParkFeature, State

# (code, name, region). Regions are a simple grouping chosen for this project.
STATES = [
    ("AK", "Alaska", "West"),
    ("AR", "Arkansas", "Southeast"),
    ("AS", "American Samoa", "Territory"),
    ("AZ", "Arizona", "Southwest"),
    ("CA", "California", "West"),
    ("CO", "Colorado", "Mountain West"),
    ("FL", "Florida", "Southeast"),
    ("HI", "Hawaii", "West"),
    ("ID", "Idaho", "Mountain West"),
    ("IN", "Indiana", "Midwest"),
    ("KY", "Kentucky", "Southeast"),
    ("ME", "Maine", "Northeast"),
    ("MI", "Michigan", "Midwest"),
    ("MN", "Minnesota", "Midwest"),
    ("MO", "Missouri", "Midwest"),
    ("MT", "Montana", "Mountain West"),
    ("NC", "North Carolina", "Southeast"),
    ("ND", "North Dakota", "Midwest"),
    ("NM", "New Mexico", "Southwest"),
    ("NV", "Nevada", "Mountain West"),
    ("OH", "Ohio", "Midwest"),
    ("OR", "Oregon", "West"),
    ("SC", "South Carolina", "Southeast"),
    ("SD", "South Dakota", "Midwest"),
    ("TN", "Tennessee", "Southeast"),
    ("TX", "Texas", "Southwest"),
    ("UT", "Utah", "Mountain West"),
    ("VA", "Virginia", "Southeast"),
    ("VI", "U.S. Virgin Islands", "Territory"),
    ("WA", "Washington", "West"),
    ("WV", "West Virginia", "Southeast"),
    ("WY", "Wyoming", "Mountain West"),
]

# All 64 national parks, as of December 2026 (Chiricahua became the 64th on 2026-10-20).
#
# (code, name, established as a national park, entrance fee in $, size in acres, [state codes])
#
# Sources: established date and acreage from the Wikipedia list of national parks
# (NPS acreage report, 2023; Chiricahua 2026). Fees from the NPS fee pages as
# collected on parksandlegends.com, checked 2026-11-23. Fees change, so check
# nps.gov/aboutus/entrance-fee-prices.htm before presenting.
#
# Entrance fee notes:
#   * It is the standard private-vehicle price for 7 days. $0 means free entry.
#   * Carlsbad Caverns, Denali, Dry Tortugas and Guadalupe Mountains charge per
#     person instead, and Isle Royale charges $7 per person per day. Their per-person
#     price is stored.
#   * Crater Lake, Lassen Volcanic and Mesa Verde cost less off-season. The in-season price is stored.
#   * Sequoia and Kings Canyon are separate parks that share one NPS code (SEKI) and one
#     fee. The primary key must be unique, so this project gives them the codes SEQU and KICA.
PARKS = [
    ("ACAD", "Acadia National Park", "1919-02-26", 35, "49071.40", ["ME"]),
    ("NPSA", "National Park of American Samoa", "1988-10-31", 0, "8256.67", ["AS"]),
    ("ARCH", "Arches National Park", "1971-11-12", 30, "76678.98", ["UT"]),
    ("BADL", "Badlands National Park", "1978-11-10", 30, "242755.94", ["SD"]),
    ("BIBE", "Big Bend National Park", "1944-06-12", 30, "801163.21", ["TX"]),
    ("BISC", "Biscayne National Park", "1980-06-28", 0, "172971.11", ["FL"]),
    ("BLCA", "Black Canyon of the Gunnison National Park", "1999-10-21", 30, "30779.83", ["CO"]),
    ("BRCA", "Bryce Canyon National Park", "1928-02-25", 35, "35835.08", ["UT"]),
    ("CANY", "Canyonlands National Park", "1964-09-12", 30, "337597.83", ["UT"]),
    ("CARE", "Capitol Reef National Park", "1971-12-18", 20, "241904.50", ["UT"]),
    ("CAVE", "Carlsbad Caverns National Park", "1930-05-14", 15, "46766.45", ["NM"]),
    ("CHIS", "Channel Islands National Park", "1980-03-05", 0, "249561.00", ["CA"]),
    ("CHIR", "Chiricahua National Park", "2026-10-20", 0, "12024.73", ["AZ"]),
    ("CONG", "Congaree National Park", "2003-11-10", 0, "26692.60", ["SC"]),
    ("CRLA", "Crater Lake National Park", "1902-05-22", 30, "183224.05", ["OR"]),
    ("CUVA", "Cuyahoga Valley National Park", "2000-10-11", 0, "32571.89", ["OH"]),
    ("DEVA", "Death Valley National Park", "1994-10-31", 30, "3408395.63", ["CA", "NV"]),
    ("DENA", "Denali National Park", "1917-02-26", 15, "4740911.16", ["AK"]),
    ("DRTO", "Dry Tortugas National Park", "1992-10-26", 15, "64701.22", ["FL"]),
    ("EVER", "Everglades National Park", "1934-05-30", 35, "1508938.57", ["FL"]),
    ("GAAR", "Gates of the Arctic National Park", "1980-12-02", 0, "7523897.45", ["AK"]),
    ("JEFF", "Gateway Arch National Park", "2018-02-22", 0, "192.83", ["MO"]),
    ("GLAC", "Glacier National Park", "1910-05-11", 35, "1013126.39", ["MT"]),
    ("GLBA", "Glacier Bay National Park", "1980-12-02", 0, "3223383.43", ["AK"]),
    ("GRCA", "Grand Canyon National Park", "1919-02-26", 35, "1201647.03", ["AZ"]),
    ("GRTE", "Grand Teton National Park", "1929-02-26", 35, "310044.36", ["WY"]),
    ("GRBA", "Great Basin National Park", "1986-10-27", 0, "77180.00", ["NV"]),
    ("GRSA", "Great Sand Dunes National Park", "2004-09-24", 25, "107345.73", ["CO"]),
    ("GRSM", "Great Smoky Mountains National Park", "1934-06-15", 0, "522426.88", ["NC", "TN"]),
    ("GUMO", "Guadalupe Mountains National Park", "1972-09-30", 10, "86367.10", ["TX"]),
    ("HALE", "Haleakalā National Park", "1961-07-01", 30, "33488.98", ["HI"]),
    ("HAVO", "Hawaiʻi Volcanoes National Park", "1916-08-01", 30, "344812.18", ["HI"]),
    ("HOSP", "Hot Springs National Park", "1921-03-04", 0, "5554.15", ["AR"]),
    ("INDU", "Indiana Dunes National Park", "2019-02-15", 25, "15349.08", ["IN"]),
    ("ISRO", "Isle Royale National Park", "1940-04-03", 7, "571790.30", ["MI"]),
    ("JOTR", "Joshua Tree National Park", "1994-10-31", 30, "795155.85", ["CA"]),
    ("KATM", "Katmai National Park", "1980-12-02", 0, "3674529.33", ["AK"]),
    ("KEFJ", "Kenai Fjords National Park", "1980-12-02", 0, "669650.05", ["AK"]),
    ("KICA", "Kings Canyon National Park", "1940-03-04", 35, "461901.20", ["CA"]),
    ("KOVA", "Kobuk Valley National Park", "1980-12-02", 0, "1750716.16", ["AK"]),
    ("LACL", "Lake Clark National Park", "1980-12-02", 0, "2619816.49", ["AK"]),
    ("LAVO", "Lassen Volcanic National Park", "1916-08-09", 30, "106589.02", ["CA"]),
    ("MACA", "Mammoth Cave National Park", "1941-07-01", 0, "72472.87", ["KY"]),
    ("MEVE", "Mesa Verde National Park", "1906-06-29", 30, "52485.17", ["CO"]),
    ("MORA", "Mount Rainier National Park", "1899-03-02", 30, "236381.64", ["WA"]),
    ("NERI", "New River Gorge National Park", "2020-12-27", 0, "7021.00", ["WV"]),
    ("NOCA", "North Cascades National Park", "1968-10-02", 0, "504780.94", ["WA"]),
    ("OLYM", "Olympic National Park", "1938-06-29", 30, "922649.41", ["WA"]),
    ("PEFO", "Petrified Forest National Park", "1962-12-09", 25, "221390.21", ["AZ"]),
    ("PINN", "Pinnacles National Park", "2013-01-10", 30, "26685.73", ["CA"]),
    ("REDW", "Redwood National Park", "1968-10-02", 0, "138999.37", ["CA"]),
    ("ROMO", "Rocky Mountain National Park", "1915-01-26", 35, "265847.74", ["CO"]),
    ("SAGU", "Saguaro National Park", "1994-10-14", 25, "92876.75", ["AZ"]),
    ("SEQU", "Sequoia National Park", "1890-09-25", 35, "404062.63", ["CA"]),
    ("SHEN", "Shenandoah National Park", "1935-12-26", 30, "200445.92", ["VA"]),
    ("THRO", "Theodore Roosevelt National Park", "1978-11-10", 30, "70446.89", ["ND"]),
    ("VIIS", "Virgin Islands National Park", "1956-08-02", 0, "15052.33", ["VI"]),
    ("VOYA", "Voyageurs National Park", "1975-04-08", 0, "218222.35", ["MN"]),
    ("WHSA", "White Sands National Park", "2019-12-20", 25, "146344.31", ["NM"]),
    ("WICA", "Wind Cave National Park", "1903-01-09", 0, "33970.84", ["SD"]),
    ("WRST", "Wrangell–St. Elias National Park", "1980-12-02", 0, "8323146.48", ["AK"]),
    ("YELL", "Yellowstone National Park", "1872-03-01", 35, "2219790.71", ["WY", "MT", "ID"]),
    ("YOSE", "Yosemite National Park", "1890-10-01", 35, "761747.50", ["CA"]),
    ("ZION", "Zion National Park", "1919-11-19", 35, "147242.66", ["UT"]),
]

# Sample facilities, lodging and features for a few parks, so the park detail
# page and the report's feature filter have something to show. Add more in the admin.
EXTRAS = {
    "YELL": {
        "facilities": [("Visitor Center", "Canyon Visitor Education Center", "Seasonal")],
        "lodging": [("Lodge", "Old Faithful Inn")],
        "features": [("Water", "Yellowstone River"), ("Earth", "Old Faithful Geyser")],
    },
    "GRCA": {
        "facilities": [("Visitor Center", "Grand Canyon Visitor Center", "Varies by season")],
        "lodging": [("Campground", "Mather Campground")],
        "features": [("Earth", "Grand Canyon"), ("Water", "Colorado River")],
    },
    "YOSE": {
        "facilities": [("Visitor Center", "Yosemite Valley Visitor Center", "Varies by season")],
        "lodging": [("Campground", "Upper Pines Campground")],
        "features": [("Earth", "Half Dome"), ("Water", "Merced River")],
    },
    "ACAD": {
        "facilities": [("Visitor Center", "Hulls Cove Visitor Center", "Seasonal")],
        "lodging": [("Campground", "Blackwoods Campground")],
        "features": [("Earth", "Cadillac Mountain"), ("Water", "Atlantic Coastline")],
    },
}


class Command(BaseCommand):
    help = "Load all 64 US national parks with their states. Safe to run more than once."

    @transaction.atomic
    def handle(self, *args, **options):
        for abbrev, name, region in STATES:
            State.objects.update_or_create(abbrev=abbrev, defaults={"name": name, "region": region})

        for code, name, established, fee, size, state_codes in PARKS:
            park, _ = Park.objects.update_or_create(
                park_id=code,
                defaults={
                    "name": name,
                    "established": date.fromisoformat(established),
                    "entrance_fee": Decimal(fee),
                    "size": Decimal(size),
                },
            )
            states = State.objects.filter(abbrev__in=state_codes)
            if states.count() != len(state_codes):
                raise CommandError(f"{code}: one of {state_codes} is missing from STATES.")
            park.states.set(states)

            # Child rows are added only when the park has none yet, so running
            # this command twice does not create duplicates.
            extras = EXTRAS.get(code, {})
            if extras.get("facilities") and not park.facilities.exists():
                for ftype, fname, hours in extras["facilities"]:
                    Facility.objects.create(park=park, facility_type=ftype, name=fname, hours=hours)
            if extras.get("lodging") and not park.lodging.exists():
                for ltype, lname in extras["lodging"]:
                    Lodging.objects.create(park=park, lodging_type=ltype, name=lname)
            if extras.get("features") and not park.features.exists():
                for ftype, fname in extras["features"]:
                    ParkFeature.objects.create(park=park, feature_type=ftype, name=fname)

        self.stdout.write(self.style.SUCCESS(
            f"Loaded {len(STATES)} states and {len(PARKS)} parks."
        ))
