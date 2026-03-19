"""
Google Calendar API client for interacting with Google Calendar.
Handles OAuth 2.0 authentication and calendar operations.
"""

import os
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


class GoogleCalendarClient:
    """Client for interacting with Google Calendar API."""
    
    SCOPES = ['https://www.googleapis.com/auth/calendar']
    
    def __init__(self, credentials_path: str = "credentials.json", token_path: str = "token.json"):
        """
        Initialize the Google Calendar client.
        
        Args:
            credentials_path: Path to OAuth 2.0 credentials JSON file.
            token_path: Path to store/load OAuth token.
        """
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = None
        self._authenticate()
    
    def _authenticate(self) -> None:
        """Authenticate and build the Google Calendar service."""
        creds = None
        
        # Load existing token
        if os.path.exists(self.token_path):
            try:
                creds = Credentials.from_authorized_user_file(self.token_path, self.SCOPES)
            except Exception as e:
                print(f"Error loading token: {e}")
        
        # If no valid credentials, get new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    print(f"Error refreshing token: {e}")
                    creds = None
            
            if not creds:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"Credentials file not found: {self.credentials_path}. "
                        "Please download OAuth 2.0 credentials from Google Cloud Console."
                    )
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, self.SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # Save credentials for next run
            with open(self.token_path, 'w') as token:
                token.write(creds.to_json())
        
        self.service = build('calendar', 'v3', credentials=creds)
    
    def list_events(
        self,
        start_date: str,
        end_date: str,
        calendar_id: str = 'primary'
    ) -> List[Dict[str, Any]]:
        """
        List events in a date range.
        
        Args:
            start_date: Start date in ISO format (YYYY-MM-DD) or RFC3339.
            end_date: End date in ISO format (YYYY-MM-DD) or RFC3339.
            calendar_id: Calendar ID (default: 'primary').
            
        Returns:
            List of event dictionaries.
        """
        try:
            # Convert dates to RFC3339 format if needed
            time_min = self._parse_date(start_date)
            time_max = self._parse_date(end_date, end_of_day=True)
            
            events_result = self.service.events().list(
                calendarId=calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                maxResults=100,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            # Format events for return
            formatted_events = []
            for event in events:
                formatted_events.append(self._format_event(event))
            
            return formatted_events
        
        except HttpError as e:
            print(f"Error listing events: {e}")
            return []
    
    def get_event_details(self, event_id: str, calendar_id: str = 'primary') -> Optional[Dict[str, Any]]:
        """
        Get details of a specific event.
        
        Args:
            event_id: ID of the event.
            calendar_id: Calendar ID (default: 'primary').
            
        Returns:
            Event dictionary or None if not found.
        """
        try:
            event = self.service.events().get(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
            
            return self._format_event(event)
        
        except HttpError as e:
            print(f"Error getting event details: {e}")
            return None
    
    def search_events(self, keyword: str, calendar_id: str = 'primary') -> List[Dict[str, Any]]:
        """
        Search events by keyword.
        
        Args:
            keyword: Keyword to search for in event titles and descriptions.
            calendar_id: Calendar ID (default: 'primary').
            
        Returns:
            List of matching event dictionaries.
        """
        try:
            # Get events from a wide time range (last 6 months to next 6 months)
            now = datetime.utcnow()
            time_min = (now - timedelta(days=180)).isoformat() + 'Z'
            time_max = (now + timedelta(days=180)).isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId=calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                maxResults=1000,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            # Filter by keyword
            matching_events = []
            keyword_lower = keyword.lower()
            
            for event in events:
                title = event.get('summary', '').lower()
                description = event.get('description', '').lower()
                
                if keyword_lower in title or keyword_lower in description:
                    matching_events.append(self._format_event(event))
            
            return matching_events
        
        except HttpError as e:
            print(f"Error searching events: {e}")
            return []
    
    def create_event(
        self,
        title: str,
        date: str,
        start_time: str,
        end_time: str,
        description: str = "",
        location: str = "",
        calendar_id: str = 'primary'
    ) -> Dict[str, Any]:
        """
        Create a new calendar event.
        
        Args:
            title: Event title.
            date: Date in YYYY-MM-DD format.
            start_time: Start time in HH:MM format (24-hour).
            end_time: End time in HH:MM format (24-hour).
            description: Event description.
            location: Event location.
            calendar_id: Calendar ID (default: 'primary').
            
        Returns:
            Dictionary with 'success', 'event', and 'message' keys.
        """
        try:
            # Check for conflicts first
            conflict_check = self._check_availability(date, start_time, end_time, calendar_id)
            if not conflict_check['available']:
                return {
                    'success': False,
                    'event': None,
                    'message': f"Conflict detected: {conflict_check['message']}"
                }
            
            # Parse datetime
            start_datetime = self._parse_datetime(date, start_time)
            end_datetime = self._parse_datetime(date, end_time)
            
            # Create event
            event = {
                'summary': title,
                'description': description,
                'location': location,
                'start': {
                    'dateTime': start_datetime.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': end_datetime.isoformat(),
                    'timeZone': 'UTC',
                },
            }
            
            created_event = self.service.events().insert(
                calendarId=calendar_id,
                body=event
            ).execute()
            
            return {
                'success': True,
                'event': self._format_event(created_event),
                'message': 'Event created successfully'
            }
        
        except HttpError as e:
            return {
                'success': False,
                'event': None,
                'message': f"Error creating event: {e}"
            }
    
    def _check_availability(
        self,
        date: str,
        start_time: str,
        end_time: str,
        calendar_id: str = 'primary'
    ) -> Dict[str, Any]:
        """
        Check if a time slot is available.
        
        Args:
            date: Date in YYYY-MM-DD format.
            start_time: Start time in HH:MM format.
            end_time: End time in HH:MM format.
            calendar_id: Calendar ID.
            
        Returns:
            Dictionary with 'available' boolean and 'message' string.
        """
        try:
            start_datetime = self._parse_datetime(date, start_time)
            end_datetime = self._parse_datetime(date, end_time)
            
            # Get events for the day
            day_start = start_datetime.replace(hour=0, minute=0, second=0)
            day_end = day_start + timedelta(days=1)
            
            events = self.list_events(
                day_start.isoformat() + 'Z',
                day_end.isoformat() + 'Z',
                calendar_id
            )
            
            # Check for overlaps
            for event in events:
                event_start = datetime.fromisoformat(event['start'].replace('Z', '+00:00'))
                event_end = datetime.fromisoformat(event['end'].replace('Z', '+00:00'))
                
                # Check if there's an overlap
                if not (end_datetime <= event_start or start_datetime >= event_end):
                    return {
                        'available': False,
                        'message': f"Conflicts with existing event: {event['title']} ({event['start']} - {event['end']})"
                    }
            
            return {
                'available': True,
                'message': 'Time slot is available'
            }
        
        except Exception as e:
            return {
                'available': False,
                'message': f"Error checking availability: {e}"
            }
    
    def _parse_date(self, date_str: str, end_of_day: bool = False) -> str:
        """Parse date string to RFC3339 format."""
        try:
            # Try ISO format first
            dt = datetime.fromisoformat(date_str.replace('Z', ''))
            if end_of_day:
                dt = dt.replace(hour=23, minute=59, second=59)
            return dt.isoformat() + 'Z'
        except:
            # Try YYYY-MM-DD format
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            if end_of_day:
                dt = dt.replace(hour=23, minute=59, second=59)
            return dt.isoformat() + 'Z'
    
    def _parse_datetime(self, date: str, time: str) -> datetime:
        """Parse date and time strings to datetime object."""
        date_time_str = f"{date} {time}"
        return datetime.strptime(date_time_str, '%Y-%m-%d %H:%M')
    
    def _format_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Format Google Calendar event to standard format."""
        start = event.get('start', {})
        end = event.get('end', {})
        
        start_time = start.get('dateTime', start.get('date', ''))
        end_time = end.get('dateTime', end.get('date', ''))
        
        return {
            'id': event.get('id', ''),
            'title': event.get('summary', 'No Title'),
            'start': start_time,
            'end': end_time,
            'description': event.get('description', ''),
            'location': event.get('location', ''),
            'status': event.get('status', '')
        }

