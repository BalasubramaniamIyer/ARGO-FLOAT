from django.shortcuts import render
from django.http import JsonResponse
from django.db.models import Count, Max, Min, Avg, Q
from .models import MetaTech, Prof, BgChem
from datetime import datetime
import json
import math


from django.http import JsonResponse
from .models import Prof
import math

# ... (keep all your other view functions like get_dashboard_data, etc.)

def isnan(value):
    """
    Custom check for NaN values that is safe for different data types.
    """
    try:
        return math.isnan(float(value))
    except (TypeError, ValueError):
        return False

def get_float_trajectory(request, float_id):
    """
    This view fetches all latitude and longitude points for a given float's entire history
    to draw its path on the map. It handles errors and invalid data gracefully.
    """
    print(f"--- Firing get_float_trajectory for float_id: {float_id} ---")
    
    try:
        # Query all profile points that have a valid lat/lon, ordered by cycle number
        # This ensures the path is drawn in the correct chronological order.
        trajectory_points = Prof.objects.filter(
            metatech__float_id=float_id
        ).exclude(
            latitude__isnull=True,
            longitude__isnull=True
        ).order_by('metatech__cycle_number').select_related('metatech')

        if not trajectory_points.exists():
            print(f"WARNING: No valid trajectory points found in the database for float {float_id}.")
            # Return an empty list, which the frontend can handle.
            return JsonResponse({'trajectory': []})

        trajectory_data = []
        for point in trajectory_points:
            # Safely convert latitude and longitude to float, handling potential NaN values.
            lat = float(point.latitude) if not isnan(point.latitude) else None
            lng = float(point.longitude) if not isnan(point.longitude) else None

            # Only add the point to our list if both latitude and longitude are valid numbers.
            if lat is not None and lng is not None:
                trajectory_data.append({
                    'lat': lat,
                    'lng': lng,
                    'cycle': point.metatech.cycle_number,
                    'date': point.juld.strftime('%Y-%m-%d') if point.juld else 'N/A'
                })
        
        print(f"SUCCESS: Built trajectory with {len(trajectory_data)} valid points for float {float_id}.")
        return JsonResponse({'trajectory': trajectory_data})

    except Exception as e:
        print(f"CRITICAL ERROR in get_float_trajectory for float_id {float_id}: {e}")
        # Return a server error response if something goes wrong.
        return JsonResponse({'error': 'A server error occurred while fetching the trajectory.'}, status=500)

def dashboard_view(request):
    """Render the main dashboard page"""
    return render(request, 'argo_app/dashboard.html')

def get_dashboard_data(request):
    """Get all dashboard data including floats, KPIs, and profiles"""
    print("DEBUG: get_dashboard_data called")
    
    floats_data = []
    unique_float_ids = MetaTech.objects.values_list('float_id', flat=True).distinct()
    print(f"DEBUG: Found {unique_float_ids.count()} unique float IDs")
    
    for float_id in unique_float_ids[:10]:  # Limit to first 10 for testing
        latest_meta = MetaTech.objects.filter(
            float_id=float_id
        ).order_by('-cycle_number', '-level').first()
        
        if not latest_meta:
            continue
            
        latest_prof = Prof.objects.filter(
            metatech__float_id=float_id
        ).exclude(
            latitude__isnull=True, longitude__isnull=True
        ).order_by('-metatech__cycle_number').first()
        
        is_active = latest_meta.cycle_number > 50
        
        float_data = {
            'id': float_id,
            'location': [
                float(latest_prof.latitude) if latest_prof and latest_prof.latitude else latest_meta.launch_latitude or 0,
                float(latest_prof.longitude) if latest_prof and latest_prof.longitude else latest_meta.launch_longitude or 0
            ],
            'status': 'Active' if is_active else 'Inactive',
            'project': latest_meta.project_name or 'Unknown Project',
            'pi_name': latest_meta.pi_name or 'Unknown PI',
            'deployment_date': latest_meta.launch_date.strftime('%Y-%m-%d') if latest_meta.launch_date else 'Unknown',
            'cycle_number': latest_meta.cycle_number or 0,
            'float_type': 'BGC ARGO' if 'BGC' in (latest_meta.project_name or '') else 'CORE ARGO'
        }
        floats_data.append(float_data)
    
    # Calculate KPIs
    active_floats = len([f for f in floats_data if f['status'] == 'Active'])
    max_cycle_info = MetaTech.objects.aggregate(Max('cycle_number'))
    total_profiles = max_cycle_info['cycle_number__max'] or 0
    total_measurements = Prof.objects.count()
    bgc_floats = len([f for f in floats_data if f['float_type'] == 'BGC ARGO'])
    
    print(f"DEBUG: Returning {len(floats_data)} floats")
    
    return JsonResponse({
        'floats': floats_data,
        'kpis': {
            'active_floats': active_floats,
            'total_profiles': total_profiles,
            'measurements': total_measurements,
            'bgc_floats': bgc_floats
        }
    })

def get_float_cycles(request, float_id):
    """Get all available cycles for a specific float"""
    print(f"DEBUG: get_float_cycles called for float_id: {float_id}")
    
    cycles = list(MetaTech.objects.filter(
        float_id=float_id
    ).values_list('cycle_number', flat=True).distinct().order_by('cycle_number'))
    
    cycle_list = cycles
    print(f"DEBUG: Found cycles: {cycle_list}")
    
    return JsonResponse({
        'float_id': float_id,
        'cycles': cycle_list,
        'total_cycles': len(cycle_list),
        'latest_cycle': max(cycle_list) if cycle_list else 0
    })

#def get_float_profile(request, float_id):
    """Get profile data for a specific float and cycle - FIXED NaN handling"""
    print(f"DEBUG: get_float_profile called for float_id: {float_id}")
    
    # Get cycle number from query parameters (default to latest)
    cycle_number = request.GET.get('cycle', None)
    
    profiles = Prof.objects.filter(
        metatech__float_id=float_id
    ).select_related('metatech')
    
    print(f"DEBUG: Found {profiles.count()} total profiles for float {float_id}")
    
    if not profiles.exists():
        print(f"DEBUG: No profiles found for float {float_id}")
        return JsonResponse({'error': 'No profiles found'}, status=404)
    
    # If no specific cycle requested, get latest cycle
    if cycle_number is None:
        latest_cycle = profiles.aggregate(Max('metatech__cycle_number'))['metatech__cycle_number__max']
        cycle_number = latest_cycle
    else:
        cycle_number = int(cycle_number)
    
    print(f"DEBUG: Using cycle: {cycle_number}")
    
    # Get profiles for the specific cycle
    cycle_profiles = profiles.filter(
        metatech__cycle_number=cycle_number
    ).order_by('pres')
    
    print(f"DEBUG: Found {cycle_profiles.count()} profiles for cycle {cycle_number}")
    
    if not cycle_profiles.exists():
        return JsonResponse({
            'error': f'No profiles found for cycle {cycle_number}',
            'float_id': float_id,
            'requested_cycle': cycle_number
        }, status=404)
    
    # Build depth profile data - FIXED to replace NaN with null
    depth_data = {
        'labels': [],  # pressure values
        'temperature': [],
        'salinity': []
    }
    
    valid_temp_points = 0
    valid_sal_points = 0
    
    for profile in cycle_profiles:
        # Pressure (label)
        pres_val = None if profile.pres is None or isnan(profile.pres) else float(profile.pres)
        if pres_val is not None:
            depth_data['labels'].append(pres_val)
            
            # Temperature - Replace NaN with null
            temp_val = None if profile.temp is None or isnan(profile.temp) else float(profile.temp)
            depth_data['temperature'].append(temp_val)
            if temp_val is not None:
                valid_temp_points += 1
            
            # Salinity - Replace NaN with null
            sal_val = None if profile.psal is None or isnan(profile.psal) else float(profile.psal)
            depth_data['salinity'].append(sal_val)
            if sal_val is not None:
                valid_sal_points += 1
    
    print(f"DEBUG: Built depth profile with {len(depth_data['labels'])} pressure points")
    print(f"DEBUG: Valid temp points: {valid_temp_points}, Valid sal points: {valid_sal_points}")
    

    


    
    # Build time series data (surface temperature over cycles) - FIXED NaN
    surface_profiles = profiles.filter(pres__lt=10).order_by('metatech__cycle_number')
    time_series_data = {
        'labels': [],
        'surface_temp': []
    }
    
    for profile in surface_profiles:
        temp_val = None if profile.temp is None or isnan(profile.temp) else float(profile.temp)
        if temp_val is not None:
            cycle_label = f"Cycle {profile.metatech.cycle_number}"
            if profile.juld:
                cycle_label = profile.juld.strftime('%Y-%m')
            
            time_series_data['labels'].append(cycle_label)
            time_series_data['surface_temp'].append(temp_val)
    
    print(f"DEBUG: Built time series with {len(time_series_data['labels'])} points")
    
    # Get all available cycles for this float
    all_cycles = list(profiles.values_list('metatech__cycle_number', flat=True).distinct().order_by('metatech__cycle_number'))
    
    response_data = {
        'float_id': float_id,
        'current_cycle': cycle_number,
        'available_cycles': all_cycles,
        'depth_profile': depth_data,
        'time_series': time_series_data,
        'data_quality': {
            'valid_temp_points': valid_temp_points,
            'valid_sal_points': valid_sal_points,
            'total_points': len(depth_data['labels'])
        }
    }
    
    print(f"DEBUG: Sending response with cycle {cycle_number}")
    return JsonResponse(response_data)


# Django View Function (Unchanged, as it already provides linked depth_profile and bgc_profile)
def get_float_profile(request, float_id):
    """Get profile data for a specific float and cycle - includes BGC arrays"""
    print(f"DEBUG: get_float_profile called for float_id: {float_id}")

    # Get cycle number from query parameters (default to latest)
    cycle_number = request.GET.get('cycle', None)

    # Prefetch bg_chems to avoid N+1
    profiles = Prof.objects.filter(
        metatech__float_id=float_id
    ).select_related('metatech').prefetch_related('bg_chems')

    print(f"DEBUG: Found {profiles.count()} total profiles for float {float_id}")

    if not profiles.exists():
        print(f"DEBUG: No profiles found for float {float_id}")
        return JsonResponse({'error': 'No profiles found'}, status=404)

    if cycle_number is None:
        latest_cycle = profiles.aggregate(Max('metatech__cycle_number'))['metatech__cycle_number__max']
        cycle_number = latest_cycle
    else:
        cycle_number = int(cycle_number)

    print(f"DEBUG: Using cycle: {cycle_number}")

    # Profiles for that cycle ordered by pressure
    cycle_profiles = profiles.filter(
        metatech__cycle_number=cycle_number
    ).order_by('pres')

    print(f"DEBUG: Found {cycle_profiles.count()} profiles for cycle {cycle_number}")

    if not cycle_profiles.exists():
        return JsonResponse({
            'error': f'No profiles found for cycle {cycle_number}',
            'float_id': float_id,
            'requested_cycle': cycle_number
        }, status=404)

    # Prepare depth profile arrays (align all arrays to the same pressure labels)
    depth_data = {
        'labels': [],        # pressures
        'temperature': [],
        'salinity': []
    }

    # Prepare BGC arrays aligned to same labels
    bgc_keys = {
        'chla': 'chla',
        'bbp700': 'bbp700',
        'doxy': 'doxy',
        'nitrate': 'nitrate',
        'cdom': 'cdom',
        'ph': 'ph_in_situ_total'
    }
    bgc_data = {k: [] for k in bgc_keys.keys()}

    valid_temp_points = 0
    valid_sal_points = 0
    bgc_valid_counters = {k: 0 for k in bgc_keys.keys()}

    for profile in cycle_profiles:
        pres_val = None if profile.pres is None or isnan(profile.pres) else float(profile.pres)
        if pres_val is None:
            # skip rows without valid pressure
            continue

        depth_data['labels'].append(pres_val)

        temp_val = None if profile.temp is None or isnan(profile.temp) else float(profile.temp)
        depth_data['temperature'].append(temp_val)
        if temp_val is not None:
            valid_temp_points += 1

        sal_val = None if profile.psal is None or isnan(profile.psal) else float(profile.psal)
        depth_data['salinity'].append(sal_val)
        if sal_val is not None:
            valid_sal_points += 1

        # BGC - try to use the first related BgChem row for this Prof if exists
        bg = None
        if hasattr(profile, 'bg_chems'):
            bg_qs = profile.bg_chems.all()
            if bg_qs.exists():
                bg = bg_qs.first()

        for key, bg_field in bgc_keys.items():
            if bg is None:
                bgc_data[key].append(None)
            else:
                val = getattr(bg, bg_field, None)
                val = None if val is None or isnan(val) else float(val)
                bgc_data[key].append(val)
                if val is not None:
                    bgc_valid_counters[key] += 1

    # Time series (surface temp)
    surface_profiles = profiles.filter(pres__lt=10).order_by('metatech__cycle_number')
    time_series_data = {'labels': [], 'surface_temp': []}
    for profile in surface_profiles:
        temp_val = None if profile.temp is None or isnan(profile.temp) else float(profile.temp)
        if temp_val is not None:
            cycle_label = f"Cycle {profile.metatech.cycle_number}"
            if profile.juld:
                cycle_label = profile.juld.strftime('%Y-%m')
            time_series_data['labels'].append(cycle_label)
            time_series_data['surface_temp'].append(temp_val)

    # available cycles list
    all_cycles = list(profiles.values_list('metatech__cycle_number', flat=True).distinct().order_by('metatech__cycle_number'))

    response_data = {
        'float_id': float_id,
        'current_cycle': cycle_number,
        'available_cycles': all_cycles,
        'depth_profile': depth_data,
        'bgc_profile': bgc_data,   # <--- NEW: bgc arrays aligned with depth_profile.labels
        'time_series': time_series_data,
        'data_quality': {
            'valid_temp_points': valid_temp_points,
            'valid_sal_points': valid_sal_points,
            'bgc_valid_points': bgc_valid_counters,
            'total_points': len(depth_data['labels'])
        }
    }

    print(f"DEBUG: Sending response with cycle {cycle_number}")
    return JsonResponse(response_data)

def get_float_details(request, float_id):
    """Get detailed information for a specific float"""
    print(f"DEBUG: get_float_details called for float_id: {float_id}")
    
    latest_meta = MetaTech.objects.filter(float_id=float_id).first()
    if not latest_meta:
        print(f"DEBUG: No metadata found for float {float_id}")
        return JsonResponse({'error': 'Float not found'}, status=404)
    
    latest_prof = Prof.objects.filter(
        metatech__float_id=float_id
    ).select_related('metatech').order_by('-metatech__cycle_number', '-metatech__level').first()
    
    # Get statistics
    total_cycles = MetaTech.objects.filter(float_id=float_id).aggregate(
        max_cycle=Max('cycle_number'),
        min_cycle=Min('cycle_number')
    )
    
    response_data = {
        'float_id': float_id,
        'basic_info': {
            'status': 'Active' if total_cycles['max_cycle'] and total_cycles['max_cycle'] > 50 else 'Inactive',
            'project': latest_meta.project_name or 'Unknown Project',
            'pi_name': latest_meta.pi_name or 'Unknown PI',
            'deployment_date': latest_meta.launch_date.strftime('%Y-%m-%d') if latest_meta.launch_date else 'Unknown',
            'platform_type': latest_meta.platform_type or 'ARGO',
            'wmo_id': latest_meta.platform_number or float_id,
            'data_centre': latest_meta.data_centre or 'Unknown'
        },
        'cycle_info': {
            'current_cycle': total_cycles['max_cycle'] or 0,
            'total_cycles': (total_cycles['max_cycle'] or 0) - (total_cycles['min_cycle'] or 0) + 1,
            'first_cycle': total_cycles['min_cycle'] or 0
        }
    }
    
    print(f"DEBUG: Sending float details response")
    return JsonResponse(response_data)






from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse
import google.generativeai as genai
import json

# Replace with your actual Gemini API key
GEMINI_API_KEY = 'AIzaSyDFt3Qq5-0cWXqE3E1CcARfbQCZZ_35JUo'
genai.configure(api_key=GEMINI_API_KEY)

# The ARGO DATA_CONTENT from your script
DATA_CONTENT = '''
id,float_id,cycle_number,level,platform_number,platform_type,float_serial_no,wmo_inst_type,project_name,data_centre,pi_name,launch_date,launch_latitude,launch_longitude,start_date,sensor,sensor_maker,sensor_model,sensor_serial_no,parameter,parameter_units,parameter_accuracy
3325,6990609,32,100,6990609,ARVOR,23011,844,Argo INDIA,IN,M Ravichandran,2023-09-23 00:34:00+05:30,7.92,88.64,2023-09-23 00:34:00+05:30,CTD_TEMP,SBE,SBE41CP,19194,TEMP,deg C,
3326,6990609,32,101,6990609,ARVOR,23011,844,Argo INDIA,IN,M Ravichandran,2023-09-23 00:34:00+05:30,7.92,88.64,2023-09-23 00:34:00+05:30,CTD_TEMP,SBE,SBE41CP,19194,TEMP,deg C,
3327,6990609,32,102,6990609,ARVOR,23011,844,Argo INDIA,IN,M Ravichandran,2023-09-23 00:34:00+05:30,7.92,88.64,2023-09-23 00:34:00+05:30,CTD_TEMP,SBE,SBE41CP,19194,TEMP,deg C,
3328,6990609,32,103,6990609,ARVOR,23011,844,Argo INDIA,IN,M Ravichandran,2023-09-23 00:34:00+05:30,7.92,88.64,2023-09-23 00:34:00+05:30,CTD_TEMP,SBE,SBE41CP,19194,TEMP,deg C,

id,direction,data_mode,juld,juld_qc,juld_location,latitude,longitude,position_qc,positioning_system,profile_pres_qc,profile_temp_qc,profile_psal_qc,vertical_sampling_scheme,config_mission_number,pres,pres_qc,pres_adjusted,pres_adjusted_qc,pres_adjusted_error,temp,temp_qc,temp_adjusted,temp_adjusted_qc,temp_adjusted_error,psal,psal_qc,psal_adjusted,psal_adjusted_qc,psal_adjusted_error,scientific_calib_equation,scientific_calib_coefficient,scientific_calib_comment,scientific_calib_date,metatech_id
10159,A,D,2023-10-07 19:24:03+05:30,b'1',2023-10-07 19:24:03+05:30,7.933333,89.85,1,GPS,b'A',b'A',b'A',Primary sampling: averaged [],1,1413,1,1413,1,2.4,4.842,1,4.842,1,0.002,34.863,1,,,,,,,,,10159
10160,A,D,2023-10-07 19:24:03+05:30,b'1',2023-10-07 19:24:03+05:30,7.933333,89.85,1,GPS,b'A',b'A',b'A',Primary sampling: averaged [],1,1438.2,1,1438.2,1,2.4,4.75,1,4.75,1,0.002,34.859,1,,,,,,,,,10160
10161,A,D,2023-10-07 19:24:03+05:30,b'1',2023-10-07 19:24:03+05:30,7.933333,89.85,1,GPS,b'A',b'A',b'A',Primary sampling: averaged [],1,1463.4,1,1463.4,1,2.4,4.658,1,4.658,1,0.002,34.855,1,,,,,,,,,10161
10162,A,D,2023-10-07 19:24:03+05:30,b'1',2023-10-07 19:24:03+05:30,7.933333,89.85,1,GPS,b'A',b'A',b'A',Primary sampling: averaged [],1,1488.6,1,1488.6,1,2.4,4.566,1,4.566,1,0.002,34.85101,1,,,,,,,,,10162
10163,A,D,2023-10-07 19:24:03+05:30,b'1',2023-10-07 19:24:03+05:30,7.933333,89.85,1,GPS,b'A',b'A',b'A',Primary sampling: averaged [],1,1513.8,1,1513.8,1,2.4,4.474,1,4.474,1,0.002,34.84701,1,,,,,,,,,10163
10164,A,D,2023-10-07 19:24:03+05:30,b'1',2023-10-07 19:24:03+05:30,7.933333,89.85,1,GPS,b'A',b'A',b'A',Primary sampling: averaged [],1,1539,1,1539,1,2.4,4.382,1,4.382,1,0.002,34.84301,1,,,,,,,,,10164
'''

def generate_summary(user_query):
    model = genai.GenerativeModel('gemini-1.5-flash-001@latest')
    prompt = f"""
    You are a chatbot summarizing oceanographic data. The user asked: '{user_query}'.
    
    Based on this data:
    {DATA_CONTENT}
    
    Provide a simple to understand human readable messages concise summary in a few sentences, focusing on average values, last few depth levels, and cycle numbers. Include key measurements like temperature, pressure, and salinity.
    """
    response = model.generate_content(prompt)
    return response.text.strip()

@csrf_exempt
@require_POST
def chatbot_view(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
        user_query = body.get("query", "").strip()
        if not user_query:
            return JsonResponse({"error": "No query provided"}, status=400)

        summary = generate_summary(user_query)
        return JsonResponse({"reply": summary})

    except Exception as e:
        print(f"ERROR in chatbot_view: {e}")
        return JsonResponse({"error": "Server error while generating response"}, status=500)






from django.http import HttpResponse
import csv
import io

def download_float_data(request, float_id):
    fmt = request.GET.get("format", "csv")

    # Query all profiles for this float
    profiles = Prof.objects.filter(metatech__float_id=float_id)

    if fmt == "csv":
        # Create CSV in memory
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["cycle", "date", "lat", "lon", "pressure", "temperature", "salinity"])
        for p in profiles:
            writer.writerow([
                p.metatech.cycle_number,
                p.juld.strftime("%Y-%m-%d") if p.juld else "",
                p.latitude, p.longitude, p.pres, p.temp, p.psal
            ])
        response = HttpResponse(buffer.getvalue(), content_type="text/csv")
        response['Content-Disposition'] = f'attachment; filename="float_{float_id}.csv"'
        return response

    elif fmt == "netcdf":
        # Example dummy NetCDF — here you’d use xarray/netCDF4 to build real file
        import xarray as xr
        import tempfile
        import os

        data = {
            "pressure": [p.pres for p in profiles if p.pres],
            "temperature": [p.temp for p in profiles if p.temp],
            "salinity": [p.psal for p in profiles if p.psal],
        }
        ds = xr.Dataset(
            {k: ("obs", v) for k, v in data.items()},
            coords={"obs": range(len(data["pressure"]))}
        )

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".nc")
        ds.to_netcdf(tmp.name)
        tmp.seek(0)
        with open(tmp.name, "rb") as f:
            response = HttpResponse(f.read(), content_type="application/netcdf")
            response['Content-Disposition'] = f'attachment; filename="float_{float_id}.nc"'
        os.unlink(tmp.name)
        return response

    return HttpResponse("Invalid format", status=400)

