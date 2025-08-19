from sqlalchemy import desc
from app import app, db
from flask import render_template, redirect, url_for, flash
from controllers.helper import get_daywise_booking_data
from models import ParkingLot, ParkingSpot, Reservation, User
from datetime import datetime
from flask_login import login_required, current_user
from login_manager import login_manager


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/user/lots')
@login_required
def user_lots():
    if current_user.role != 'user':
        flash('Unauthorized access!')
        return redirect(url_for('index'))
    lots = ParkingLot.query.all()
    
    lots_with_status = []
    for lot in lots:
        total_spots = lot.max_spots
        occupied = ParkingSpot.query.filter_by(lot_id=lot.id, status='O').count()
        available = total_spots - occupied
        lots_with_status.append({
            'lot': lot,
            'available': available,
            'occupied': occupied
        })
    return render_template('user_lots.html', lots=lots_with_status)

@app.route('/user/book/<int:lot_id>', methods=['POST'])
@login_required
def book_spot(lot_id):
    if current_user.role != 'user':
        flash('Unauthorized access!')
        return redirect(url_for('index'))
    
    spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='A').first()
    if not spot:
        flash('No spots available in this lot!')
        return redirect(url_for('user_lots'))

    
    spot.status = 'O'
    db.session.add(spot)
    db.session.commit()

    reservation = Reservation(
        spot_id=spot.id,
        user_id=current_user.id,
        parking_timestamp=datetime.utcnow()
    )
    db.session.add(reservation)
    db.session.commit()

    flash(f'Spot {spot.id} booked successfully!')
    return redirect(url_for('user_reservations'))

@app.route('/user/reservations')
@login_required
def user_reservations():
    if current_user.role != 'user':
        flash('Unauthorized access!')
        return redirect(url_for('index'))

    reservations = Reservation.query.filter_by(user_id=current_user.id, leaving_timestamp=None).all()
    return render_template('user_reservations.html', reservations=reservations)

@app.route('/user/release/<int:res_id>', methods=['POST'])
@login_required
def release_spot(res_id):
    if current_user.role != 'user':
        flash('Unauthorized access!')
        return redirect(url_for('index'))

    reservation = Reservation.query.get_or_404(res_id)
    if reservation.user_id != current_user.id:
        flash('Unauthorized release!')
        return redirect(url_for('user_reservations'))

    spot = ParkingSpot.query.get(reservation.spot_id)
    spot.status = 'A'
    db.session.add(spot)

    reservation.leaving_timestamp = datetime.utcnow()
    leaveing_timestamp = reservation.leaving_timestamp
    parking_timestamp = reservation.parking_timestamp
    duration = (1 + (leaveing_timestamp - parking_timestamp).total_seconds() // 3600.0)
    reservation.cost = (duration * spot.lot.price).__round__(2)

    db.session.add(reservation)
    db.session.commit()

    flash(f'Spot {spot.id} released. Cost: ₹{reservation.cost}')
    return redirect(url_for('user_reservations'))

@app.route('/user/history')
@login_required
def user_history():
    if current_user.role != 'user':
        flash('Unauthorized access!')
        return redirect(url_for('index'))
    
    history = (Reservation.query
                .filter_by(user_id=current_user.id)
                .order_by(Reservation.parking_timestamp.desc())
                .all())
    return render_template('user_history.html', history=history)

@app.route('/user/dashboard')
@login_required
def user_dashboard():
    if current_user.role != 'user':
        return redirect(url_for('index'))
    
    active_reservations = Reservation.query.filter_by(user_id=current_user.id, leaving_timestamp=None).all()
    active_count = len(active_reservations)

    history_reservations = Reservation.query.filter(
        Reservation.user_id == current_user.id,
        Reservation.leaving_timestamp.isnot(None)
    ).all()
    history_count = len(history_reservations)
    total_cost = sum([res.cost or 0 for res in history_reservations])

    recent_reservations = Reservation.query.filter_by(user_id=current_user.id)\
        .order_by(desc(Reservation.parking_timestamp)).limit(5).all()

    chart_labels, chart_data = get_daywise_booking_data(current_user.id)

    return render_template(
        'user_dashboard.html',
        active_count=active_count,
        history_count=history_count,
        total_cost=total_cost,
        recent_reservations=recent_reservations,
        chart_labels=chart_labels,
        chart_data=chart_data
    )