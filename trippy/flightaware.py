'''
Author : Tim Nguyen
Desc : Small wrapper around FlightAware AeroAPI for looking up flights
email: tim7@bu.edu
'''
import requests
from datetime import datetime
from django.conf import settings
from django.utils import timezone

BASE_URL = "https://aeroapi.flightaware.com/aeroapi"


class FlightAwareError(Exception):
    '''Cleaner way to show errors for debugging purposes'''


def _get(path, params=None):
    '''
    Send a GET request to FlightAware with our API key and return the JSON
    args:
        path: AeroAPI path with base URL
        params: optional dict of query parameters
    output: response JSON with code dissecting
    '''
    if not settings.FLIGHTAWARE_API_KEY:
        raise FlightAwareError("FlightAware API key is not set.")
    try:
        response = requests.get(
            BASE_URL + path,
            headers={"x-apikey": settings.FLIGHTAWARE_API_KEY},
            params=params,
            timeout=10,
        )
    except requests.RequestException:
        raise FlightAwareError("Couldn't reach FlightAware. Try again later")
    if response.status_code == 404:
        raise FlightAwareError("FlightAware doesn't know that flight number")
    if response.status_code == 429:
        raise FlightAwareError("Too many lookups. Try again later")
    if response.status_code != 200:
        raise FlightAwareError(f"FlightAware error ({response.status_code}).")
    return response.json()


def _parse_time(value):
    '''
    Convert Flightaware ISO time into datatime
    in: ISO time -> datetime format
    '''
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


from zoneinfo import ZoneInfo

def find_flight(airline, flight_number, flight_date):
    '''
    Return the FlightAware flight dict for this airline + number on this date (local departure date)
    args:
        airline: ICAO code like "B6" for jetBlue
        flight_number
        flight_date: local departure time
    output: flightaware flgiht dict
    '''
    airline = airline.replace(" ", "").upper()
    ident = f"{airline}{flight_number}"

    # ident_type=designator: treat "B6919" as JetBlue 919, not the tail number B-6919, was bug during testing
    # by default, we will not be looking up by tail number
    data = _get(f"/flights/{ident}", params={"ident_type": "designator", "max_pages": 1})

    for flight in data.get("flights", []):
        # skip anything that isn't actually this airline
        if airline not in (flight.get("operator_iata"), flight.get("operator_icao"), flight.get("operator")):
            continue

        departs = _parse_time(flight.get("scheduled_out") or flight.get("scheduled_off"))
        if not departs:
            continue

        # compare dates in the departure airport's time zone (a 11pm BOS flight is still "that day")
        tz_name = (flight.get("origin") or {}).get("timezone")
        local = departs.astimezone(ZoneInfo(tz_name)) if tz_name else timezone.localtime(departs)
        if local.date() == flight_date:
            return flight

    raise FlightAwareError(f"No {ident} flight found on {flight_date:%b %d}. "
                        "FlightAware only shows flights about 2 days ahead.")


def map_status(flight):
    '''
    Turn FlightAware's status into one of our FlightStatus choices
    args:
        flgiht: Flightaware flight dict
    output: Flight status
    '''
    from .models import FlightLeg
    status = (flight.get("status") or "").lower()
    if flight.get("cancelled"):
        return FlightLeg.FlightStatus.CANCELLED
    if flight.get("actual_in") or "arrived" in status:
        return FlightLeg.FlightStatus.ARRIVED
    if flight.get("actual_out") or "en route" in status:
        return FlightLeg.FlightStatus.DEPARTED
    if (flight.get("departure_delay") or 0) >= 15 * 60:   # delay is in seconds
        return FlightLeg.FlightStatus.DELAYED
    return FlightLeg.FlightStatus.ONTIME


def apply_flight(leg, flight):
    '''
    Copy the FlightAware data onto a FlightLeg
    args:
        leg: the FlightLeg to fill in
        flight: FlightAware flight dict from find_flight or get_flight_by_id
    output: None
    '''
    origin = flight.get("origin") or {}
    destination = flight.get("destination") or {}

    leg.fa_flight_id = flight.get("fa_flight_id", "")
    leg.origin_city = f"{origin.get('city', '')} ({origin.get('code_iata') or origin.get('code', '')})"
    leg.destination_city = f"{destination.get('city', '')} ({destination.get('code_iata') or destination.get('code', '')})"
    leg.scheduled_departure = _parse_time(flight.get("scheduled_out"))
    leg.estimated_actual_departure = _parse_time(flight.get("actual_out") or flight.get("estimated_out"))
    leg.scheduled_arrival = _parse_time(flight.get("scheduled_in"))
    leg.estimated_actual_arrival = _parse_time(flight.get("actual_in") or flight.get("estimated_in"))
    leg.departure_gate = flight.get("gate_origin") or ""
    leg.arrival_gate = flight.get("gate_destination") or ""
    leg.terminal = flight.get("terminal_origin") or ""
    leg.aircraft_type = flight.get("aircraft_type") or ""
    leg.inbound_flight = flight.get("inbound_fa_flight_id") or ""
    leg.status = map_status(flight)
    leg.last_refreshed = timezone.now()
    leg.origin_tz = origin.get("timezone") or ""
    leg.destination_tz = destination.get("timezone") or ""

def get_flight_by_id(fa_flight_id):
    '''
    Fetch one exact flight by its FlightAware id
    args:
        fa_flight_id: FA's own system for tracking flights
    output: flightaware dict
    '''
    data = _get(f"/flights/{fa_flight_id}", params={"ident_type": "fa_flight_id"})
    flights = data.get("flights") or []
    if not flights:
        raise FlightAwareError("FlightAware no longer has data for this flight.")
    return flights[0]

def apply_inbound(leg):
    '''
    Fill in where our plane is coming from and when it lands
    args:
        leg: FlightLeg with inbound_flight set
    output:
        None
    '''
    if not leg.inbound_flight:
        return
    data = _get(f"/flights/{leg.inbound_flight}", params={"ident_type": "fa_flight_id"})
    flights = data.get("flights") or []
    if not flights:
        return
    f = flights[0]
    origin = f.get("origin") or {}

    leg.inbound_ident = f"{f.get('operator_iata') or f.get('operator') or ''} {f.get('flight_number') or ''}".strip()
    leg.inbound_origin = f"{origin.get('city', '')} ({origin.get('code_iata') or origin.get('code', '')})"
    leg.inbound_status = f.get("status") or ""
    leg.inbound_arrival = _parse_time(f.get("actual_in") or f.get("estimated_in") or f.get("scheduled_in"))

