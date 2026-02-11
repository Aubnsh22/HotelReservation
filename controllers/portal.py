# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request
from datetime import datetime
import logging
import os

_logger = logging.getLogger(__name__)


class HotelReservationPortal(http.Controller):

    @http.route(['/hotel', '/hotel/home'], type='http', auth='public', website=True)
    def hotel_home(self, **kwargs):
        """Display hotel homepage"""
        rooms = request.env['hotel.room'].sudo().search([
            ('status', '=', 'available')
        ], limit=6)
        
        values = {
            'rooms': rooms,
            'user': request.env.user,
        }
        
        return request.render('hotel_reservation_system.hotel_home_template', values)

    # External Website Routes - Serve static HTML files
    @http.route(['/hotel/website', '/hotel/website/index.html'], type='http', auth='public')
    def website_index(self, **kwargs):
        """Serve the external website homepage"""
        return self._serve_website_file('index.html')

    @http.route('/hotel/website/<path:filepath>', type='http', auth='public')
    def website_static(self, filepath, **kwargs):
        """Serve static website files (HTML, CSS, JS)"""
        return self._serve_website_file(filepath)

    def _serve_website_file(self, filepath):
        """Helper to serve files from the website directory"""
        try:
            # Get the module path
            import os
            module_path = os.path.dirname(os.path.dirname(__file__))
            file_path = os.path.join(module_path, 'website', filepath)
            
            # Security check - ensure file is within website directory
            if not os.path.abspath(file_path).startswith(os.path.join(module_path, 'website')):
                return request.not_found()
            
            # Check if file exists
            if not os.path.exists(file_path):
                return request.not_found()
            
            # Determine content type
            content_types = {
                '.html': 'text/html',
                '.css': 'text/css',
                '.js': 'application/javascript',
                '.json': 'application/json',
                '.png': 'image/png',
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.gif': 'image/gif',
                '.svg': 'image/svg+xml',
                '.ico': 'image/x-icon',
            }
            
            ext = os.path.splitext(filepath)[1].lower()
            content_type = content_types.get(ext, 'application/octet-stream')
            
            # Read and return file
            with open(file_path, 'rb') as f:
                content = f.read()
            
            return request.make_response(
                content,
                headers=[
                    ('Content-Type', content_type),
                    ('Cache-Control', 'public, max-age=3600'),
                ]
            )
            
        except Exception as e:
            _logger.error(f"Error serving website file {filepath}: {e}")
            return request.not_found()

    # JSON API Routes for the external website
    @http.route('/hotel/api/rooms', type='json', auth='public', methods=['POST'], csrf=False)
    def api_get_rooms(self, **kwargs):
        """API endpoint to get all available rooms"""
        try:
            _logger.info("API get_rooms called")
            rooms = request.env['hotel.room'].sudo().search([])
            
            _logger.info(f"Found {len(rooms)} rooms")
            
            result = {
                'success': True,
                'rooms': [{
                    'id': room.id,
                    'name': room.name,
                    'room_number': room.room_number,
                    'room_type': room.room_type,
                    'price_per_night': float(room.price_per_night),
                    'capacity': room.capacity,
                    'status': room.status,
                } for room in rooms if room.status == 'available']
            }
            
            _logger.info(f"Returning {len(result['rooms'])} available rooms")
            return result
        except Exception as e:
            _logger.error(f"Error in api_get_rooms: {e}", exc_info=True)
            return {'success': False, 'error': str(e)}
    
    @http.route('/hotel/api/rooms/http', type='http', auth='public', methods=['GET', 'POST'], csrf=False)
    def api_get_rooms_http(self, **kwargs):
        """HTTP API endpoint to get all available rooms"""
        try:
            import json
            _logger.info("HTTP API get_rooms called")
            rooms = request.env['hotel.room'].sudo().search([])
            
            _logger.info(f"Found {len(rooms)} rooms")
            
            result = {
                'success': True,
                'rooms': [{
                    'id': room.id,
                    'name': room.name,
                    'room_number': room.room_number,
                    'room_type': room.room_type,
                    'price_per_night': float(room.price_per_night),
                    'capacity': room.capacity,
                    'status': room.status,
                } for room in rooms if room.status == 'available']
            }
            
            _logger.info(f"Returning {len(result['rooms'])} available rooms")
            
            return request.make_response(
                json.dumps(result),
                headers=[('Content-Type', 'application/json')]
            )
        except Exception as e:
            _logger.error(f"Error in api_get_rooms_http: {e}", exc_info=True)
            return request.make_response(
                json.dumps({'success': False, 'error': str(e)}),
                headers=[('Content-Type', 'application/json')]
            )

    @http.route('/hotel/my/bookings', type='http', auth='user', website=True)
    def my_bookings(self, **kwargs):
        """Display user's booking history"""
        user = request.env.user
        
        # Try to get user's email from multiple sources
        user_email = user.email or user.partner_id.email or user.login
        
        # Build search domain - search by email or username
        domain = []
        if user_email:
            domain = ['|', '|',
                      ('client_id.email', '=', user_email),
                      ('client_id.email', 'ilike', user_email),
                      ('client_name', 'ilike', user.name)]
        else:
            # If no email, search by username
            domain = [('client_name', 'ilike', user.name)]
        
        reservations = request.env['hotel.reservation'].sudo().search(
            domain, 
            order='create_date desc'
        )
        
        values = {
            'reservations': reservations,
            'user': user,
            'debug_email': user_email,
            'debug_name': user.name,
        }
        
        return request.render('hotel_reservation_system.hotel_my_bookings_template', values)

    @http.route('/hotel/reservation/form', type='http', auth='public', website=True)
    def hotel_reservation_form(self, **kwargs):
        """Display hotel reservation form"""
        # Get available rooms
        rooms = request.env['hotel.room'].sudo().search([
            ('status', '=', 'available')
        ])
        
        values = {
            'rooms': rooms,
            'check_in': kwargs.get('check_in', ''),
            'check_out': kwargs.get('check_out', ''),
            'error': kwargs.get('error', ''),
            'success': kwargs.get('success', ''),
        }
        
        return request.render('hotel_reservation_system.hotel_reservation_form_template', values)

    @http.route('/hotel/reservation/check_availability', type='json', auth='public', methods=['POST'])
    def check_availability(self, check_in, check_out, **kwargs):
        """Check room availability via AJAX"""
        try:
            check_in_date = datetime.strptime(check_in, '%Y-%m-%d').date()
            check_out_date = datetime.strptime(check_out, '%Y-%m-%d').date()
            
            _logger.info(f"Checking availability from {check_in_date} to {check_out_date}")
            
            if check_out_date <= check_in_date:
                return {
                    'success': False,
                    'message': 'Check-out date must be after check-in date'
                }
            
            # Find available rooms (exclude maintenance status only, not occupied)
            all_rooms = request.env['hotel.room'].sudo().search([('status', '!=', 'maintenance')])
            available_rooms = []
            
            _logger.info(f"Total rooms found (excluding maintenance): {len(all_rooms)}")
            
            for room in all_rooms:
                # Check for overlapping reservations only
                domain = [
                    ('room_id', '=', room.id),
                    ('status', '!=', 'cancelled'),
                    '|',
                    '&', ('check_in', '<=', check_in_date), ('check_out', '>', check_in_date),
                    '&', ('check_in', '<', check_out_date), ('check_out', '>=', check_out_date),
                ]
                
                overlapping = request.env['hotel.reservation'].sudo().search(domain, limit=1)
                
                if not overlapping:
                    nights = (check_out_date - check_in_date).days
                    total_price = room.price_per_night * nights
                    
                    available_rooms.append({
                        'id': room.id,
                        'name': room.name,
                        'room_number': room.room_number,
                        'room_type': room.room_type,
                        'price_per_night': room.price_per_night,
                        'total_price': total_price,
                        'capacity': room.capacity,
                        'nights': nights
                    })
                    _logger.info(f"Room {room.room_number} is available")
                else:
                    _logger.info(f"Room {room.room_number} has overlapping reservation")
            
            _logger.info(f"Found {len(available_rooms)} available rooms")
            
            return {
                'success': True,
                'rooms': available_rooms
            }
            
        except Exception as e:
            _logger.error(f"Error checking availability: {str(e)}")
            return {
                'success': False,
                'message': str(e)
            }
    
    @http.route('/hotel/api/reservation/create', type='json', auth='public', methods=['POST'], csrf=False)
    def api_create_reservation(self, **kwargs):
        """API endpoint to create reservation as guest (no login required)"""
        try:
            params = kwargs
            
            # Extract data
            room_id = params.get('room_id')
            client_name = params.get('client_name')
            client_email = params.get('client_email')
            client_phone = params.get('client_phone')
            check_in = params.get('check_in')
            check_out = params.get('check_out')
            
            # Validate
            if not all([room_id, client_name, client_email, client_phone, check_in, check_out]):
                return {
                    'success': False,
                    'error': 'Missing required fields'
                }
            
            # Convert dates
            check_in_date = datetime.strptime(check_in, '%Y-%m-%d').date()
            check_out_date = datetime.strptime(check_out, '%Y-%m-%d').date()
            
            # Find or create client
            Client = request.env['hotel.client'].sudo()
            client = Client.search([('email', '=', client_email)], limit=1)
            
            if not client:
                client = Client.create({
                    'name': client_name,
                    'email': client_email,
                    'phone': client_phone,
                })
            else:
                client.write({
                    'name': client_name,
                    'phone': client_phone,
                })
            
            # Get room
            room = request.env['hotel.room'].sudo().browse(room_id)
            
            if not room.exists():
                return {
                    'success': False,
                    'error': 'Room not found'
                }
            
            # Check availability
            if not room.check_availability(check_in_date, check_out_date):
                return {
                    'success': False,
                    'error': 'Room not available for selected dates'
                }
            
            # Create reservation
            reservation = request.env['hotel.reservation'].sudo().create({
                'client_id': client.id,
                'room_id': room.id,
                'check_in': check_in_date,
                'check_out': check_out_date,
                'status': 'draft'
            })
            
            return {
                'success': True,
                'reservation': {
                    'id': reservation.id,
                    'name': reservation.name,
                    'booking_code': reservation.booking_code,
                    'client_name': reservation.client_name,
                    'room_name': reservation.room_id.name,
                    'check_in': str(reservation.check_in),
                    'check_out': str(reservation.check_out),
                    'total_price': float(reservation.total_price),
                    'nights': reservation.nights,
                    'status': reservation.status
                }
            }
            
        except Exception as e:
            _logger.error(f"Error creating reservation via API: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    @http.route('/hotel/api/user/signup', type='json', auth='public', methods=['POST'], csrf=False)
    def api_user_signup(self, **kwargs):
        """API endpoint to register a new guest user (saved as hotel.client)"""
        try:
            params = kwargs
            
            name = params.get('name')
            email = params.get('email')
            phone = params.get('phone')
            password = params.get('password')
            
            # Validate
            if not all([name, email, phone, password]):
                return {
                    'success': False,
                    'error': 'Missing required fields'
                }
            
            # Check if email already exists
            Client = request.env['hotel.client'].sudo()
            existing = Client.search([('email', '=', email)], limit=1)
            
            if existing:
                return {
                    'success': False,
                    'error': 'Email already registered. Please login instead.'
                }
            
            # Create client with password (store hashed password in password_hash field)
            # TODO: In production, use proper password hashing (bcrypt, etc.)
            client = Client.create({
                'name': name,
                'email': email,
                'phone': phone,
                'password_hash': password  # In production, hash this!
            })
            
            return {
                'success': True,
                'user': {
                    'id': client.id,
                    'name': client.name,
                    'email': client.email,
                    'phone': client.phone
                }
            }
            
        except Exception as e:
            _logger.error(f"Error in user signup: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    @http.route('/hotel/api/user/login', type='json', auth='public', methods=['POST'], csrf=False)
    def api_user_login(self, **kwargs):
        """API endpoint to login guest user (check hotel.client)"""
        try:
            params = kwargs
            
            email = params.get('email')
            password = params.get('password')
            
            if not email or not password:
                return {
                    'success': False,
                    'error': 'Email and password required'
                }
            
            # Find client by email
            Client = request.env['hotel.client'].sudo()
            client = Client.search([('email', '=', email)], limit=1)
            
            if not client:
                return {
                    'success': False,
                    'error': 'Invalid email or password'
                }
            
            # Check password (simple check from password_hash - in production, use proper hashing)
            # TODO: Use bcrypt or similar for proper password verification
            if client.password_hash and client.password_hash == password:
                return {
                    'success': True,
                    'user': {
                        'id': client.id,
                        'name': client.name,
                        'email': client.email,
                        'phone': client.phone
                    }
                }
            else:
                return {
                    'success': False,
                    'error': 'Invalid email or password'
                }
            
        except Exception as e:
            _logger.error(f"Error in user login: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    @http.route('/hotel/api/booking/lookup', type='json', auth='public', methods=['POST'], csrf=False)
    def api_booking_lookup(self, **kwargs):
        """API endpoint to lookup booking by code"""
        try:
            params = kwargs
            
            booking_code = params.get('booking_code', '').strip().upper()
            
            if not booking_code:
                return {
                    'success': False,
                    'error': 'Booking code is required'
                }
            
            # Get reservation by booking code
            result = request.env['hotel.reservation'].sudo().get_by_booking_code(booking_code)
            
            return result
            
        except Exception as e:
            _logger.error(f"Error in booking lookup: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    @http.route('/hotel/reservation/submit', type='http', auth='public', website=True, methods=['POST'], csrf=False)
    def submit_reservation(self, **post):
        """Submit reservation form - require login"""
        try:
            # Check if user is logged in
            if request.env.user._is_public():
                # Store form data in session and redirect to login
                request.session['pending_reservation'] = post
                return request.redirect('/web/login?redirect=/hotel/reservation/process')
            
            # User is logged in, process the reservation
            return self._process_reservation(post)
            
        except Exception as e:
            _logger.error(f"Error submitting reservation: {str(e)}", exc_info=True)
            return request.redirect('/hotel/reservation/form?error=%s' % str(e))

    @http.route('/hotel/reservation/process', type='http', auth='user', website=True)
    def process_reservation(self, **kwargs):
        """Process pending reservation after login"""
        try:
            # Get pending reservation data from session
            post = request.session.get('pending_reservation')
            if not post:
                return request.redirect('/hotel/reservation/form?error=No pending reservation found')
            
            # Clear session data
            request.session.pop('pending_reservation', None)
            
            # Process the reservation
            return self._process_reservation(post)
            
        except Exception as e:
            _logger.error(f"Error processing reservation: {str(e)}", exc_info=True)
            return request.redirect('/hotel/reservation/form?error=%s' % str(e))

    def _process_reservation(self, post):
        """Internal method to process reservation data"""
        try:
            # Extract form data
            room_id = int(post.get('room_id'))
            client_name = post.get('client_name')
            client_email = post.get('client_email')
            client_phone = post.get('client_phone')
            passport_number = post.get('passport_number', '')
            check_in = post.get('check_in')
            check_out = post.get('check_out')
            
            # Validate required fields
            if not all([room_id, client_name, client_email, check_in, check_out]):
                return request.redirect('/hotel/reservation/form?error=Missing required fields')
            
            # Convert dates
            check_in_date = datetime.strptime(check_in, '%Y-%m-%d').date()
            check_out_date = datetime.strptime(check_out, '%Y-%m-%d').date()
            
            # Find or create client
            Client = request.env['hotel.client'].sudo()
            client = Client.search([('email', '=', client_email)], limit=1)
            
            if not client:
                client = Client.create({
                    'name': client_name,
                    'email': client_email,
                    'phone': client_phone,
                    'passport_number': passport_number
                })
            else:
                # Update client info if needed
                client.write({
                    'name': client_name,
                    'phone': client_phone,
                    'passport_number': passport_number
                })
            
            # Get room
            room = request.env['hotel.room'].sudo().browse(room_id)
            
            if not room.exists():
                return request.redirect('/hotel/reservation/form?error=Room not found')
            
            # Check availability
            if not room.check_availability(check_in_date, check_out_date):
                return request.redirect('/hotel/reservation/form?error=Room not available for selected dates')
            
            # Create reservation
            reservation = request.env['hotel.reservation'].sudo().create({
                'client_id': client.id,
                'room_id': room.id,
                'check_in': check_in_date,
                'check_out': check_out_date,
                'status': 'draft'
            })
            
            # Redirect to confirmation page
            return request.redirect(f'/hotel/reservation/confirmation/{reservation.id}')
            
        except Exception as e:
            _logger.error(f"Error submitting reservation: {str(e)}")
            return request.redirect(f'/hotel/reservation/form?error={str(e)}')

    @http.route('/hotel/reservation/confirmation/<int:reservation_id>', type='http', auth='public', website=True)
    def reservation_confirmation(self, reservation_id, **kwargs):
        """Display reservation confirmation"""
        reservation = request.env['hotel.reservation'].sudo().browse(reservation_id)
        
        if not reservation.exists():
            return request.redirect('/hotel/reservation/form?error=Reservation not found')
        
        values = {
            'reservation': reservation
        }
        
        return request.render('hotel_reservation_system.hotel_reservation_confirmation_template', values)

    @http.route('/hotel/rooms', type='http', auth='public', website=True)
    def list_rooms(self, **kwargs):
        """List all available rooms"""
        rooms = request.env['hotel.room'].sudo().search([
            ('status', '=', 'available')
        ])
        
        values = {
            'rooms': rooms
        }
        
        return request.render('hotel_reservation_system.hotel_rooms_list_template', values)
