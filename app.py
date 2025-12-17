"""
ServicePower to Lotus Integration API

This Flask application connects to ServicePower's SOAP API to fetch and manage service tickets.
It provides RESTful endpoints that can be used to automate ticket synchronization with Lotus.
"""

from flask import Flask, request, jsonify
from zeep import Client
from zeep.transports import Transport
from requests import Session
from datetime import datetime, timedelta
import logging
import os
from functools import wraps
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration - Load from environment variables
SERVICEPOWER_WSDL = os.getenv('SERVICEPOWER_WSDL', 'https://fssstag.servicepower.com/sms/services/SPDService?wsdl')
SERVICEPOWER_USERNAME = os.getenv('SERVICEPOWER_USERNAME', '')
SERVICEPOWER_PASSWORD = os.getenv('SERVICEPOWER_PASSWORD', '')
SERVICEPOWER_COMPANY_ID = os.getenv('SERVICEPOWER_COMPANY_ID', '')

# Initialize SOAP client
soap_client = None

def init_soap_client():
    """Initialize the SOAP client for ServicePower API"""
    global soap_client
    try:
        session = Session()
        session.verify = True
        transport = Transport(session=session)
        soap_client = Client(SERVICEPOWER_WSDL, transport=transport)
        logger.info(f"SOAP client initialized successfully with WSDL: {SERVICEPOWER_WSDL}")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize SOAP client: {str(e)}")
        return False

def require_config(f):
    """Decorator to check if configuration is set"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not SERVICEPOWER_USERNAME or not SERVICEPOWER_PASSWORD or not SERVICEPOWER_COMPANY_ID:
            return jsonify({
                "error": "API not configured",
                "message": "Please set SERVICEPOWER_USERNAME, SERVICEPOWER_PASSWORD, and SERVICEPOWER_COMPANY_ID environment variables"
            }), 500
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def home():
    """API home endpoint with documentation"""
    return jsonify({
        "service": "ServicePower to Lotus Integration API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "/api/tickets": "GET - Fetch tickets from ServicePower",
            "/api/tickets/<ticket_id>": "GET - Get specific ticket details",
            "/api/tickets/<ticket_id>/update": "POST - Update ticket status",
            "/api/health": "GET - Check API health and configuration status"
        }
    })

@app.route('/api/health')
def health():
    """Health check endpoint"""
    config_status = {
        "wsdl_configured": bool(SERVICEPOWER_WSDL),
        "credentials_configured": bool(SERVICEPOWER_USERNAME and SERVICEPOWER_PASSWORD),
        "company_id_configured": bool(SERVICEPOWER_COMPANY_ID),
        "soap_client_initialized": soap_client is not None
    }

    status_code = 200 if all(config_status.values()) else 503

    return jsonify({
        "status": "healthy" if status_code == 200 else "unhealthy",
        "configuration": config_status,
        "wsdl_url": SERVICEPOWER_WSDL,
        "environment": "STAGING" if "stag" in SERVICEPOWER_WSDL.lower() else "PRODUCTION",
        "timestamp": datetime.now().isoformat()
    }), status_code

@app.route('/api/tickets', methods=['GET'])
@require_config
def get_tickets():
    """
    Fetch tickets from ServicePower

    Query Parameters:
    - start_date: Start date for ticket search (YYYY-MM-DD) - defaults to 7 days ago
    - end_date: End date for ticket search (YYYY-MM-DD) - defaults to today
    - status: Filter by ticket status (optional)
    - limit: Maximum number of tickets to return (default: 100)
    """
    try:
        # Get query parameters
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        status = request.args.get('status')
        limit = int(request.args.get('limit', 100))

        # Default to last 7 days if not specified
        if not end_date_str:
            end_date = datetime.now()
        else:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')

        if not start_date_str:
            start_date = end_date - timedelta(days=7)
        else:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')

        # Initialize SOAP client if needed
        if soap_client is None:
            if not init_soap_client():
                return jsonify({"error": "Failed to initialize SOAP client"}), 500

        # Prepare request parameters for getCallInfo
        request_params = {
            'companyID': SERVICEPOWER_COMPANY_ID,
            'userName': SERVICEPOWER_USERNAME,
            'password': SERVICEPOWER_PASSWORD,
            'fromDate': start_date.strftime('%Y-%m-%d'),
            'toDate': end_date.strftime('%Y-%m-%d')
        }

        if status:
            request_params['status'] = status

        logger.info(f"Fetching tickets from {start_date.date()} to {end_date.date()}")

        # Call ServicePower API
        response = soap_client.service.getCallInfo(**request_params)

        # Parse and format response
        tickets = parse_tickets_response(response, limit)

        return jsonify({
            "success": True,
            "count": len(tickets),
            "start_date": start_date.date().isoformat(),
            "end_date": end_date.date().isoformat(),
            "tickets": tickets
        })

    except Exception as e:
        logger.error(f"Error fetching tickets: {str(e)}")
        return jsonify({
            "error": "Failed to fetch tickets",
            "message": str(e)
        }), 500

@app.route('/api/tickets/<ticket_id>', methods=['GET'])
@require_config
def get_ticket_details(ticket_id):
    """
    Get detailed information for a specific ticket

    Path Parameters:
    - ticket_id: The ServicePower call ID
    """
    try:
        if soap_client is None:
            if not init_soap_client():
                return jsonify({"error": "Failed to initialize SOAP client"}), 500

        # Prepare request parameters
        request_params = {
            'companyID': SERVICEPOWER_COMPANY_ID,
            'userName': SERVICEPOWER_USERNAME,
            'password': SERVICEPOWER_PASSWORD,
            'callID': ticket_id
        }

        logger.info(f"Fetching details for ticket: {ticket_id}")

        # Call ServicePower API
        response = soap_client.service.getCallInfo(**request_params)

        # Parse response
        tickets = parse_tickets_response(response, limit=1)

        if not tickets:
            return jsonify({"error": "Ticket not found"}), 404

        return jsonify({
            "success": True,
            "ticket": tickets[0]
        })

    except Exception as e:
        logger.error(f"Error fetching ticket {ticket_id}: {str(e)}")
        return jsonify({
            "error": "Failed to fetch ticket details",
            "message": str(e)
        }), 500

@app.route('/api/tickets/<ticket_id>/update', methods=['POST'])
@require_config
def update_ticket(ticket_id):
    """
    Update ticket status in ServicePower

    Path Parameters:
    - ticket_id: The ServicePower call ID

    Body Parameters (JSON):
    - status: New status for the ticket
    - remarks: Optional remarks/notes
    - parts_used: Optional list of parts used
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "Request body is required"}), 400

        if soap_client is None:
            if not init_soap_client():
                return jsonify({"error": "Failed to initialize SOAP client"}), 500

        # Prepare update parameters
        update_params = {
            'companyID': SERVICEPOWER_COMPANY_ID,
            'userName': SERVICEPOWER_USERNAME,
            'password': SERVICEPOWER_PASSWORD,
            'callID': ticket_id
        }

        # Add optional fields
        if 'status' in data:
            update_params['status'] = data['status']
        if 'remarks' in data:
            update_params['remarks'] = data['remarks']
        if 'parts_used' in data:
            update_params['partsUsed'] = data['parts_used']

        logger.info(f"Updating ticket: {ticket_id}")

        # Call ServicePower API
        response = soap_client.service.updateCallInfo(**update_params)

        return jsonify({
            "success": True,
            "ticket_id": ticket_id,
            "message": "Ticket updated successfully",
            "response": str(response)
        })

    except Exception as e:
        logger.error(f"Error updating ticket {ticket_id}: {str(e)}")
        return jsonify({
            "error": "Failed to update ticket",
            "message": str(e)
        }), 500

def parse_tickets_response(response, limit=100):
    """
    Parse SOAP response and convert to JSON-friendly format

    Args:
        response: SOAP response from ServicePower
        limit: Maximum number of tickets to return

    Returns:
        List of ticket dictionaries
    """
    tickets = []

    try:
        # Handle different response structures
        if hasattr(response, 'call'):
            calls = response.call if isinstance(response.call, list) else [response.call]
        elif isinstance(response, list):
            calls = response
        elif isinstance(response, dict):
            calls = [response]
        else:
            logger.warning(f"Unexpected response type: {type(response)}")
            return tickets

        for call in calls[:limit]:
            ticket = {}

            # Extract all available fields
            # Adjust these based on actual ServicePower response structure
            fields_to_extract = [
                'callID', 'status', 'priority', 'problemDescription',
                'customerName', 'customerAddress', 'customerPhone',
                'technicianName', 'scheduledDate', 'completedDate',
                'productModel', 'serialNumber', 'warrantyStatus',
                'remarks', 'partsUsed'
            ]

            for field in fields_to_extract:
                if hasattr(call, field):
                    value = getattr(call, field)
                    # Convert datetime objects to ISO format
                    if isinstance(value, datetime):
                        value = value.isoformat()
                    ticket[field] = value

            tickets.append(ticket)

        logger.info(f"Parsed {len(tickets)} tickets from response")

    except Exception as e:
        logger.error(f"Error parsing tickets response: {str(e)}")

    return tickets

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    # Initialize SOAP client on startup
    logger.info("Starting ServicePower Integration API...")
    init_soap_client()

    # Run the Flask app
    port = int(os.getenv('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
