from flask import render_template, request, redirect, url_for, flash
from app import app, db
from models import ParkingLot, ParkingSpot, Reservation
from flask_login import login_required, current_user
from collections import defaultdict

@app.route('/admin/lots')
@login_required
def admin_lots():
    if current_user.role != 'admin':
        flash('Unauthorized access!')
        return redirect(url_for('index'))
    lots = ParkingLot.query.all()
    return render_template('admin_lots.html', lots=lots)

@app.route('/admin/lots/create', methods=['GET', 'POST'])
@login_required
def create_lot():
    if current_user.role != 'admin':
        flash('Unauthorized access!')
        return redirect(url_for('index'))

    if request.method == 'POST':
        name = request.form['prime_location_name']
        price = float(request.form['price'])
        address = request.form['address']
        pincode = request.form['pincode']
        max_spots = int(request.form['max_spots'])

        lot = ParkingLot(
            prime_location_name=name,
            price=price,
            address=address,
            pincode=pincode,
            max_spots=max_spots
        )
        db.session.add(lot)
        db.session.commit()

        for _ in range(max_spots):
            spot = ParkingSpot(lot_id=lot.id, status='A')
            db.session.add(spot)
        db.session.commit()

        flash('Parking lot created successfully!')
        return redirect(url_for('admin_lots'))

    return render_template('create_lot.html')

@app.route('/admin/lots/edit/<int:lot_id>', methods=['GET', 'POST'])
@login_required
def edit_lot(lot_id):
    if current_user.role != 'admin':
        flash('Unauthorized access!')
        return redirect(url_for('index'))

    lot = ParkingLot.query.get_or_404(lot_id)

    if request.method == 'POST':
        lot.prime_location_name = request.form['prime_location_name']
        lot.price = float(request.form['price'])
        lot.address = request.form['address']
        lot.pincode = request.form['pincode']
        new_max_spots = int(request.form['max_spots'])

        if new_max_spots > lot.max_spots:
            for _ in range(new_max_spots - lot.max_spots):
                db.session.add(ParkingSpot(lot_id=lot.id, status='A'))

        elif new_max_spots < lot.max_spots:
            n_removable = lot.max_spots - new_max_spots
            n_removable_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='A').count()
            if n_removable > n_removable_spots:
                flash(f'There are {n_removable_spots} spots available, but you are trying to remove {n_removable} spots. Cannot remove more spots than available!')
                return redirect(url_for('edit_lot', lot_id=lot.id))
            removable_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='A').limit(lot.max_spots - new_max_spots).all()
            for spot in removable_spots:
                db.session.delete(spot)

        lot.max_spots = new_max_spots
        db.session.commit()
        flash('Parking lot updated!')
        return redirect(url_for('admin_lots'))

    return render_template('edit_lot.html', lot=lot)

@app.route('/admin/lots/delete/<int:lot_id>', methods=['POST'])
@login_required
def delete_lot(lot_id):
    if current_user.role != 'admin':
        flash('Unauthorized access!')
        return redirect(url_for('index'))

    lot = ParkingLot.query.get_or_404(lot_id)
    
    occupied_count = ParkingSpot.query.filter_by(lot_id=lot.id, status='O').count()
    if occupied_count > 0:
        flash('Cannot delete lot with occupied spots!. Let them release first!')
        return redirect(url_for('admin_lots'))

    db.session.delete(lot)
    db.session.commit()
    flash('Parking lot deleted!')
    return redirect(url_for('admin_lots'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        return redirect(url_for('index'))

    total_spots = ParkingSpot.query.count()
    occupied = ParkingSpot.query.filter_by(status='O').count()
    available = ParkingSpot.query.filter_by(status='A').count()

    day_bookings = defaultdict(int)
    reservations = Reservation.query.all()
    for r in reservations:
        if r.parking_timestamp:
            day_key = r.parking_timestamp.strftime("%Y-%m-%d")
            day_bookings[day_key] += 1

    sorted_days = sorted(day_bookings.keys())
    booking_labels = sorted_days
    booking_counts = [day_bookings[d] for d in sorted_days]

    return render_template(
        'admin_dashboard.html',
        total_spots=total_spots,
        occupied=occupied,
        available=available,
        booking_labels=booking_labels,
        booking_counts=booking_counts
    )
