"""Offline place lookup: city -> latitude, longitude, IANA time zone.

Coordinates are city-centre values to about 0.01 degrees. For births outside these cities,
enter coordinates manually (from a map) — the app never guesses a location.
Historical offsets and daylight saving come from the IANA database via the time zone name.
"""
from __future__ import annotations

_K = "Asia/Kolkata"
CITIES = [
    # India
    ("Mumbai", "Maharashtra, India", 19.0760, 72.8777, _K), ("Pune", "Maharashtra, India", 18.5204, 73.8567, _K),
    ("Nagpur", "Maharashtra, India", 21.1458, 79.0882, _K), ("Nashik", "Maharashtra, India", 19.9975, 73.7898, _K),
    ("Aurangabad (Chhatrapati Sambhajinagar)", "Maharashtra, India", 19.8762, 75.3433, _K),
    ("Kolhapur", "Maharashtra, India", 16.7050, 74.2433, _K), ("Solapur", "Maharashtra, India", 17.6599, 75.9064, _K),
    ("Thane", "Maharashtra, India", 19.2183, 72.9781, _K), ("Amravati", "Maharashtra, India", 20.9374, 77.7796, _K),
    ("Nanded", "Maharashtra, India", 19.1383, 77.3210, _K), ("Sangli", "Maharashtra, India", 16.8524, 74.5815, _K),
    ("Satara", "Maharashtra, India", 17.6805, 74.0183, _K), ("Ratnagiri", "Maharashtra, India", 16.9902, 73.3120, _K),
    ("Jalgaon", "Maharashtra, India", 21.0077, 75.5626, _K), ("Akola", "Maharashtra, India", 20.7002, 77.0082, _K),
    ("Latur", "Maharashtra, India", 18.4088, 76.5604, _K), ("Ahmednagar (Ahilyanagar)", "Maharashtra, India", 19.0948, 74.7480, _K),
    ("New Delhi", "Delhi, India", 28.6139, 77.2090, _K), ("Kolkata", "West Bengal, India", 22.5726, 88.3639, _K),
    ("Chennai", "Tamil Nadu, India", 13.0827, 80.2707, _K), ("Bengaluru", "Karnataka, India", 12.9716, 77.5946, _K),
    ("Hyderabad", "Telangana, India", 17.3850, 78.4867, _K), ("Ahmedabad", "Gujarat, India", 23.0225, 72.5714, _K),
    ("Surat", "Gujarat, India", 21.1702, 72.8311, _K), ("Vadodara", "Gujarat, India", 22.3072, 73.1812, _K),
    ("Rajkot", "Gujarat, India", 22.3039, 70.8022, _K), ("Jaipur", "Rajasthan, India", 26.9124, 75.7873, _K),
    ("Jodhpur", "Rajasthan, India", 26.2389, 73.0243, _K), ("Udaipur", "Rajasthan, India", 24.5854, 73.7125, _K),
    ("Lucknow", "Uttar Pradesh, India", 26.8467, 80.9462, _K), ("Kanpur", "Uttar Pradesh, India", 26.4499, 80.3319, _K),
    ("Varanasi", "Uttar Pradesh, India", 25.3176, 82.9739, _K), ("Prayagraj", "Uttar Pradesh, India", 25.4358, 81.8463, _K),
    ("Agra", "Uttar Pradesh, India", 27.1767, 78.0081, _K), ("Mathura", "Uttar Pradesh, India", 27.4924, 77.6737, _K),
    ("Ayodhya", "Uttar Pradesh, India", 26.7922, 82.1998, _K), ("Noida", "Uttar Pradesh, India", 28.5355, 77.3910, _K),
    ("Ghaziabad", "Uttar Pradesh, India", 28.6692, 77.4538, _K), ("Meerut", "Uttar Pradesh, India", 28.9845, 77.7064, _K),
    ("Gurugram", "Haryana, India", 28.4595, 77.0266, _K), ("Chandigarh", "Chandigarh, India", 30.7333, 76.7794, _K),
    ("Amritsar", "Punjab, India", 31.6340, 74.8723, _K), ("Ludhiana", "Punjab, India", 30.9010, 75.8573, _K),
    ("Dehradun", "Uttarakhand, India", 30.3165, 78.0322, _K), ("Haridwar", "Uttarakhand, India", 29.9457, 78.1642, _K),
    ("Shimla", "Himachal Pradesh, India", 31.1048, 77.1734, _K), ("Srinagar", "Jammu & Kashmir, India", 34.0837, 74.7973, _K),
    ("Jammu", "Jammu & Kashmir, India", 32.7266, 74.8570, _K), ("Bhopal", "Madhya Pradesh, India", 23.2599, 77.4126, _K),
    ("Indore", "Madhya Pradesh, India", 22.7196, 75.8577, _K), ("Ujjain", "Madhya Pradesh, India", 23.1765, 75.7885, _K),
    ("Gwalior", "Madhya Pradesh, India", 26.2183, 78.1828, _K), ("Jabalpur", "Madhya Pradesh, India", 23.1815, 79.9864, _K),
    ("Raipur", "Chhattisgarh, India", 21.2514, 81.6296, _K), ("Patna", "Bihar, India", 25.5941, 85.1376, _K),
    ("Gaya", "Bihar, India", 24.7914, 85.0002, _K), ("Ranchi", "Jharkhand, India", 23.3441, 85.3096, _K),
    ("Jamshedpur", "Jharkhand, India", 22.8046, 86.2029, _K), ("Bhubaneswar", "Odisha, India", 20.2961, 85.8245, _K),
    ("Puri", "Odisha, India", 19.8135, 85.8312, _K), ("Guwahati", "Assam, India", 26.1445, 91.7362, _K),
    ("Shillong", "Meghalaya, India", 25.5788, 91.8933, _K), ("Imphal", "Manipur, India", 24.8170, 93.9368, _K),
    ("Agartala", "Tripura, India", 23.8315, 91.2868, _K), ("Gangtok", "Sikkim, India", 27.3389, 88.6065, _K),
    ("Siliguri", "West Bengal, India", 26.7271, 88.3953, _K), ("Visakhapatnam", "Andhra Pradesh, India", 17.6868, 83.2185, _K),
    ("Vijayawada", "Andhra Pradesh, India", 16.5062, 80.6480, _K), ("Tirupati", "Andhra Pradesh, India", 13.6288, 79.4192, _K),
    ("Warangal", "Telangana, India", 17.9689, 79.5941, _K), ("Mysuru", "Karnataka, India", 12.2958, 76.6394, _K),
    ("Mangaluru", "Karnataka, India", 12.9141, 74.8560, _K), ("Hubballi", "Karnataka, India", 15.3647, 75.1240, _K),
    ("Belagavi", "Karnataka, India", 15.8497, 74.4977, _K), ("Panaji", "Goa, India", 15.4909, 73.8278, _K),
    ("Thiruvananthapuram", "Kerala, India", 8.5241, 76.9366, _K), ("Kochi", "Kerala, India", 9.9312, 76.2673, _K),
    ("Kozhikode", "Kerala, India", 11.2588, 75.7804, _K), ("Thrissur", "Kerala, India", 10.5276, 76.2144, _K),
    ("Coimbatore", "Tamil Nadu, India", 11.0168, 76.9558, _K), ("Madurai", "Tamil Nadu, India", 9.9252, 78.1198, _K),
    ("Tiruchirappalli", "Tamil Nadu, India", 10.7905, 78.7047, _K), ("Salem", "Tamil Nadu, India", 11.6643, 78.1460, _K),
    ("Puducherry", "Puducherry, India", 11.9416, 79.8083, _K),
    # Neighbours
    ("Kathmandu", "Nepal", 27.7172, 85.3240, "Asia/Kathmandu"), ("Dhaka", "Bangladesh", 23.8103, 90.4125, "Asia/Dhaka"),
    ("Colombo", "Sri Lanka", 6.9271, 79.8612, "Asia/Colombo"), ("Karachi", "Pakistan", 24.8607, 67.0011, "Asia/Karachi"),
    ("Lahore", "Pakistan", 31.5204, 74.3587, "Asia/Karachi"), ("Thimphu", "Bhutan", 27.4728, 89.6390, "Asia/Thimphu"),
    # World
    ("Dubai", "UAE", 25.2048, 55.2708, "Asia/Dubai"), ("Abu Dhabi", "UAE", 24.4539, 54.3773, "Asia/Dubai"),
    ("Doha", "Qatar", 25.2854, 51.5310, "Asia/Qatar"), ("Muscat", "Oman", 23.5880, 58.3829, "Asia/Muscat"),
    ("Riyadh", "Saudi Arabia", 24.7136, 46.6753, "Asia/Riyadh"), ("Kuwait City", "Kuwait", 29.3759, 47.9774, "Asia/Kuwait"),
    ("Singapore", "Singapore", 1.3521, 103.8198, "Asia/Singapore"), ("Kuala Lumpur", "Malaysia", 3.1390, 101.6869, "Asia/Kuala_Lumpur"),
    ("Bangkok", "Thailand", 13.7563, 100.5018, "Asia/Bangkok"), ("Hong Kong", "China", 22.3193, 114.1694, "Asia/Hong_Kong"),
    ("Tokyo", "Japan", 35.6762, 139.6503, "Asia/Tokyo"), ("Sydney", "Australia", -33.8688, 151.2093, "Australia/Sydney"),
    ("Melbourne", "Australia", -37.8136, 144.9631, "Australia/Melbourne"), ("Auckland", "New Zealand", -36.8485, 174.7633, "Pacific/Auckland"),
    ("London", "United Kingdom", 51.5074, -0.1278, "Europe/London"), ("Leicester", "United Kingdom", 52.6369, -1.1398, "Europe/London"),
    ("Birmingham", "United Kingdom", 52.4862, -1.8904, "Europe/London"), ("Paris", "France", 48.8566, 2.3522, "Europe/Paris"),
    ("Berlin", "Germany", 52.5200, 13.4050, "Europe/Berlin"), ("Frankfurt", "Germany", 50.1109, 8.6821, "Europe/Berlin"),
    ("Amsterdam", "Netherlands", 52.3676, 4.9041, "Europe/Amsterdam"), ("Zurich", "Switzerland", 47.3769, 8.5417, "Europe/Zurich"),
    ("Nairobi", "Kenya", -1.2921, 36.8219, "Africa/Nairobi"), ("Johannesburg", "South Africa", -26.2041, 28.0473, "Africa/Johannesburg"),
    ("Durban", "South Africa", -29.8587, 31.0218, "Africa/Johannesburg"), ("Port Louis", "Mauritius", -20.1609, 57.5012, "Indian/Mauritius"),
    ("New York", "USA", 40.7128, -74.0060, "America/New_York"), ("New Jersey (Edison)", "USA", 40.5187, -74.4121, "America/New_York"),
    ("Chicago", "USA", 41.8781, -87.6298, "America/Chicago"), ("Houston", "USA", 29.7604, -95.3698, "America/Chicago"),
    ("Dallas", "USA", 32.7767, -96.7970, "America/Chicago"), ("San Francisco", "USA", 37.7749, -122.4194, "America/Los_Angeles"),
    ("San Jose", "USA", 37.3382, -121.8863, "America/Los_Angeles"), ("Los Angeles", "USA", 34.0522, -118.2437, "America/Los_Angeles"),
    ("Seattle", "USA", 47.6062, -122.3321, "America/Los_Angeles"), ("Atlanta", "USA", 33.7490, -84.3880, "America/New_York"),
    ("Washington DC", "USA", 38.9072, -77.0369, "America/New_York"), ("Boston", "USA", 42.3601, -71.0589, "America/New_York"),
    ("Toronto", "Canada", 43.6532, -79.3832, "America/Toronto"), ("Vancouver", "Canada", 49.2827, -123.1207, "America/Vancouver"),
    ("Brampton", "Canada", 43.7315, -79.7624, "America/Toronto"), ("Calgary", "Canada", 51.0447, -114.0719, "America/Edmonton"),
]


def search(q: str, limit: int = 10) -> list[dict]:
    q = (q or "").strip().lower()
    if len(q) < 2:
        return []
    starts = [c for c in CITIES if c[0].lower().startswith(q)]
    contains = [c for c in CITIES if q in (c[0] + " " + c[1]).lower() and c not in starts]
    return [{"name": n, "region": r, "latitude": la, "longitude": lo, "timezone": tz}
            for n, r, la, lo, tz in (starts + contains)[:limit]]
