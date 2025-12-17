# ServicePower to Lotus Integration API

A Flask-based REST API that connects to ServicePower's SOAP web service to fetch and manage service tickets. This API serves as a bridge between ServicePower and your Lotus system for automated ticket synchronization.

## Features

- ✅ Fetch tickets from ServicePower by date range
- ✅ Get detailed information for specific tickets
- ✅ Update ticket status and add remarks
- ✅ RESTful API endpoints for easy integration
- ✅ Health check endpoint for monitoring
- ✅ Comprehensive error handling and logging

## Prerequisites

- Python 3.8 or higher
- ServicePower account with API access
- Company ID, Username, and Password from ServicePower

## Quick Start

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Your Credentials

Copy the example environment file and add your ServicePower credentials:

```bash
# On Windows (Command Prompt):
copy .env.example .env

# On Mac/Linux or Git Bash:
cp .env.example .env
```

Then edit `.env` and fill in your actual credentials:

```env
SERVICEPOWER_WSDL=https://fssstag.servicepower.com/sms/services/SPDService?wsdl
SERVICEPOWER_USERNAME=your_actual_username
SERVICEPOWER_PASSWORD=your_actual_password
SERVICEPOWER_COMPANY_ID=your_company_id
```

**Important:**
- Start with the staging URL for testing
- Never commit your `.env` file to Git (it's already in `.gitignore`)

### 3. Run the API

```bash
python app.py
```

You should see:

```
Starting ServicePower Integration API...
SOAP client initialized successfully...
Running on http://127.0.0.1:5000
```

### 4. Test It

Open your browser and go to: `http://localhost:5000`

You should see the API documentation page.

## API Endpoints

### Home / Documentation
```
GET /
```
Returns API information and available endpoints.

### Health Check
```
GET /api/health
```
Check if the API is configured and running properly.

**Example Response:**
```json
{
  "status": "healthy",
  "configuration": {
    "wsdl_configured": true,
    "credentials_configured": true,
    "company_id_configured": true,
    "soap_client_initialized": true
  },
  "timestamp": "2024-01-15T10:30:00"
}
```

### Get Tickets
```
GET /api/tickets?start_date=2024-01-01&end_date=2024-01-15&limit=50
```

Fetch tickets from ServicePower within a date range.

**Query Parameters:**
- `start_date` (optional): Start date in YYYY-MM-DD format (defaults to 7 days ago)
- `end_date` (optional): End date in YYYY-MM-DD format (defaults to today)
- `status` (optional): Filter by ticket status
- `limit` (optional): Max tickets to return (default: 100)

**Example Request:**
```bash
curl "http://localhost:5000/api/tickets?start_date=2024-01-01&limit=10"
```

**Example Response:**
```json
{
  "success": true,
  "count": 10,
  "start_date": "2024-01-01",
  "end_date": "2024-01-15",
  "tickets": [
    {
      "callID": "12345",
      "status": "Open",
      "customerName": "John Doe",
      "problemDescription": "Refrigerator not cooling",
      "scheduledDate": "2024-01-16T10:00:00"
    }
  ]
}
```

### Get Specific Ticket
```
GET /api/tickets/{ticket_id}
```

Get detailed information for a specific ticket.

**Example Request:**
```bash
curl "http://localhost:5000/api/tickets/12345"
```

### Update Ticket
```
POST /api/tickets/{ticket_id}/update
```

Update ticket status, add remarks, or record parts used.

**Request Body:**
```json
{
  "status": "Completed",
  "remarks": "Replaced compressor. Unit now cooling properly.",
  "parts_used": "Compressor XYZ-123"
}
```

**Example Request:**
```bash
curl -X POST "http://localhost:5000/api/tickets/12345/update" \
  -H "Content-Type: application/json" \
  -d '{"status": "Completed", "remarks": "Fixed issue"}'
```

## Testing with Different Tools

### Option 1: Web Browser
Just paste the URL in your browser:
```
http://localhost:5000/api/tickets
```

### Option 2: Command Prompt (curl)
```bash
curl "http://localhost:5000/api/health"
```

### Option 3: PowerShell
```powershell
Invoke-WebRequest -Uri "http://localhost:5000/api/health" | Select-Object -Expand Content
```

### Option 4: Postman
1. Download Postman (free)
2. Create a new GET request to `http://localhost:5000/api/tickets`
3. Click Send

## Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `SERVICEPOWER_WSDL` | ServicePower WSDL URL | `https://fssstag.servicepower.com/sms/services/SPDService?wsdl` |
| `SERVICEPOWER_USERNAME` | Your API username | `your_username` |
| `SERVICEPOWER_PASSWORD` | Your API password | `your_password` |
| `SERVICEPOWER_COMPANY_ID` | Your company ID | `COMP123` |
| `PORT` | Port to run the API on | `5000` |

## Switching from Staging to Production

Once you've tested everything with staging:

1. Edit your `.env` file
2. Change the WSDL URL:
```env
SERVICEPOWER_WSDL=https://fss.servicepower.com/sms/services/SPDService?wsdl
```
3. Restart the API

## Common Issues

### "API not configured" Error
**Problem:** You haven't set up your `.env` file properly.

**Solution:**
1. Make sure you copied `.env.example` to `.env`
2. Fill in all the credentials in `.env`
3. Restart the API

### "Failed to initialize SOAP client"
**Problem:** Can't connect to ServicePower.

**Solution:**
1. Check your internet connection
2. Verify the WSDL URL is correct
3. Make sure your firewall isn't blocking the connection

### PowerShell "cannot be loaded" Error
**Problem:** PowerShell script execution is disabled.

**Solution:** Use Command Prompt instead, or see the setup guide in our chat history.

## Project Structure

```
newsp/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── .env               # Your credentials (DO NOT COMMIT)
├── .env.example       # Template for credentials
├── .gitignore         # Git ignore rules
└── README.md          # This file
```

## Next Steps

### Integrate with Lotus
Once this API is working, you can:

1. Create a scheduled task (Windows) or cron job (Mac/Linux) to fetch tickets periodically
2. Transform the ticket data to match Lotus format
3. Send the data to Lotus's API

### Example Integration Script
```python
import requests
from datetime import datetime, timedelta

# Fetch today's tickets from ServicePower
response = requests.get('http://localhost:5000/api/tickets', params={
    'start_date': datetime.now().strftime('%Y-%m-%d'),
    'limit': 50
})

tickets = response.json()['tickets']

# Transform and send to Lotus
for ticket in tickets:
    lotus_data = {
        # Transform ServicePower format to Lotus format
        'customer': ticket['customerName'],
        'description': ticket['problemDescription'],
        # ... more fields
    }
    # Send to Lotus API
    # requests.post('https://your-lotus-api.com/tickets', json=lotus_data)
```

## Support

For issues or questions:
1. Check the logs in your terminal where the API is running
2. Test the `/api/health` endpoint to verify configuration
3. Make sure you're using the correct credentials

## Security Notes

- Never commit your `.env` file
- Never share your credentials
- Use HTTPS in production
- Consider adding API key authentication for production use
- Rotate passwords regularly

## License

This is a custom integration tool. Use according to your organization's policies.
