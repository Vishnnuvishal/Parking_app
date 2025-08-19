from collections import defaultdict
from models import Reservation

def get_daywise_booking_data(user_id):
    
    reservations = Reservation.query.filter(
        Reservation.user_id == user_id,
        Reservation.leaving_timestamp.isnot(None)
    ).all()

    day_duration = defaultdict(float)

    for res in reservations:
        start = res.parking_timestamp
        end = res.leaving_timestamp
        if start and end:
            hours = (end - start).total_seconds() / 3600.0
            day_key = start.strftime("%Y-%m-%d")
            day_duration[day_key] += hours
    sorted_days = sorted(day_duration.keys())
    labels = sorted_days
    data = [round(day_duration[d], 2) for d in sorted_days]
    return labels, data