import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'argo_dash.settings')  # Update if needed
django.setup()
from argo_app.models import MetaTech, Prof, BgChem  # Import the new BgChem model

import xarray as xr
import pandas as pd
import numpy as np
from datetime import datetime

from django.utils import timezone
import pytz



import torch

def get_device_info():
    """Return and print GPU or CPU availability info"""
    if torch.cuda.is_available():
        info = {
            'device': 'GPU',
            'gpu_name': torch.cuda.get_device_name(0),
            'cuda_version': torch.version.cuda
        }
        print(f"✅ Using GPU: {info['gpu_name']} (CUDA {info['cuda_version']})")
    else:
        info = {
            'device': 'CPU',
            'gpu_name': None,
            'cuda_version': None
        }
        print("⚠️ Using CPU (no GPU available)")
    return info

get_device_info()


def safe_to_float(val):
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def safe_to_int(val, default=None):
    if val is None:
        return default
    if isinstance(val, (int, np.integer)):
        return int(val)
    try:
        f = float(val)
        if np.isnan(f):
            return default
        return int(f)
    except (ValueError, TypeError):
        return default


def to_str(val):
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (bytes, bytearray)):
        try:
            return val.decode('utf-8', errors='ignore').strip()
        except Exception:
            return str(val)
    return str(val).strip()


def parse_argo_datetime(val):
    """Parse Argo datetime strings to timezone-aware datetime"""
    s = to_str(val)
    if not s:
        return None
    
    try:
        # If duplicate with spaces, take first token
        if ' ' in s:
            s = s.split()[0]
        
        # If 14-digit Argo format
        if s.isdigit() and len(s) >= 14:
            s14 = s[:14]
            dt = datetime.strptime(s14, '%Y%m%d%H%M%S')
            return pytz.UTC.localize(dt)  # Make timezone-aware
        
        # Try ISO-like with Z
        dt = datetime.fromisoformat(s.replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = pytz.UTC.localize(dt)
        return dt
        
    except Exception:
        pass
    
    # Fallback pandas with UTC
    try:
        ts = pd.to_datetime(s, errors='coerce', utc=True)  # Force UTC
        return None if pd.isna(ts) else ts.to_pydatetime()
    except Exception:
        return None




def convert_argo_juld(juld_value, prof_ds=None):
    """Convert Argo JULD to timezone-aware Python datetime"""
    if juld_value is None or pd.isna(juld_value):
        return None
    
    try:
        # Check if it's already a datetime string
        if isinstance(juld_value, (str, np.bytes_)) or hasattr(juld_value, 'dtype'):
            # It's already a datetime string, just parse it
            datetime_str = str(juld_value)
            print(f"JULD is datetime string: {datetime_str}")
            
            # Parse the datetime string
            if 'T' in datetime_str:
                dt = pd.to_datetime(datetime_str, utc=True)
                return dt.to_pydatetime()
        else:
            # It's a Julian day number, convert from 1950-01-01
            print(f"JULD is Julian days: {juld_value}")
            reference_date = pd.Timestamp('1950-01-01', tz='UTC')
            result_date = reference_date + pd.Timedelta(days=float(juld_value))
            return result_date.to_pydatetime()
            
    except Exception as e:
        print(f"JULD conversion error for value {juld_value}: {e}")
        return None



def extract_selected_argo_data_to_db(prof_file_path, meta_file_path, tech_file_path, sprof_file_path=None):
    """
    Extracts Argo data and stores ONLY NEW CYCLES in PostgreSQL via Django models.
    Now includes Sprof file handling for BGC data.
    """
    try:
        # Check file existence
        if not os.path.exists(prof_file_path):
            raise FileNotFoundError(f"Profile file not found: {prof_file_path}")
        if not os.path.exists(meta_file_path):
            raise FileNotFoundError(f"Meta file not found: {meta_file_path}")
        if not os.path.exists(tech_file_path):
            raise FileNotFoundError(f"Tech file not found: {tech_file_path}")

        # Load datasets
        prof_ds = xr.open_dataset(prof_file_path)
        meta_ds = xr.open_dataset(meta_file_path)
        tech_ds = xr.open_dataset(tech_file_path)

        # NEW: Load Sprof dataset if provided and exists
        sprof_ds = None
        if sprof_file_path and os.path.exists(sprof_file_path):
            sprof_ds = xr.open_dataset(sprof_file_path)
            print("Variables in sprof.nc:", list(sprof_ds.variables.keys()))

        print("Variables in meta.nc:", list(meta_ds.variables.keys()))
        print("Variables in prof.nc:", list(prof_ds.variables.keys()))
        print("Variables in tech.nc:", list(tech_ds.variables.keys()))

        float_id = os.path.basename(prof_file_path).split('_')[0]

        # CHECK FOR EXISTING CYCLES - ONLY PROCESS NEW ONES
        max_existing_cycle = (
            MetaTech.objects.filter(float_id=float_id)
            .aggregate(max_cycle=django.db.models.Max('cycle_number'))['max_cycle']
        ) or -1
        
        print(f"Latest cycle in DB for float {float_id}: {max_existing_cycle}")

        # Extract meta data (same as before)
        meta_info = {}
        meta_vars = [
            'PLATFORM_NUMBER', 'PLATFORM_TYPE', 'FLOAT_SERIAL_NO', 'WMO_INST_TYPE',
            'PROJECT_NAME', 'DATA_CENTRE', 'PI_NAME', 'LAUNCH_DATE', 'LAUNCH_LATITUDE',
            'LAUNCH_LONGITUDE', 'START_DATE', 'SENSOR', 'SENSOR_MAKER', 'SENSOR_MODEL',
            'SENSOR_SERIAL_NO', 'PARAMETER', 'PARAMETER_UNITS', 'PARAMETER_ACCURACY',
            'PARAMETER_RESOLUTION', 'PREDEPLOYMENT_CALIB_EQUATION', 'PREDEPLOYMENT_CALIB_COEFFICIENT',
            'PREDEPLOYMENT_CALIB_COMMENT', 'CONFIG_PARAMETER_NAME', 'CONFIG_PARAMETER_VALUE',
            'CONFIG_MISSION_NUMBER'
        ]
        
        for var in meta_vars:
            if var in meta_ds.variables:
                val = meta_ds[var].values
                if val.ndim == 0:  # Scalar
                    meta_info[var] = val.item()
                elif val.ndim == 1 and len(val) > 0:  # 1D array, take first
                    meta_info[var] = val[0]
                else:
                    meta_info[var] = None

        # Extract profile data
        n_prof = prof_ds.dims.get('N_PROF', 0)
        n_levels = prof_ds.dims.get('N_LEVELS', 0)
        
        print(f"Profile dimensions: {n_prof} profiles × {n_levels} levels")

        metatech_objects = []
        prof_objects = []
        bgchem_objects = []  # NEW: List for BgChem objects
        new_cycles_processed = 0

        # Helper functions (same as before)
        def get_prof_value(var_name, prof_idx, ds=prof_ds):  # NEW: Allow passing dataset (prof or sprof)
            if var_name in ds.variables:
                val = ds[var_name].values
                if val.ndim == 0:  # Scalar
                    return val.item()
                elif val.ndim == 1:  # 1D array
                    return val[prof_idx] if prof_idx < len(val) else None
                elif val.ndim == 2:  # 2D array, take first level or parameter
                    return val[prof_idx, 0] if prof_idx < val.shape[0] else None
                elif val.ndim == 3:  # 3D array (e.g., calibration strings)
                    if prof_idx < val.shape[0]:
                        chars = val[prof_idx, 0, :] if val.shape[1] > 0 else val[prof_idx, :]
                        return ''.join(chars.astype(str)).strip()
                    return None
            return None

        def get_level_value(var_name, prof_idx, level_idx, ds=prof_ds):  # NEW: Allow passing dataset (prof or sprof)
            if var_name in ds.variables:
                val = ds[var_name].values
                if val.ndim == 2:  # 2D array [N_PROF, N_LEVELS]
                    if prof_idx < val.shape[0] and level_idx < val.shape[1]:
                        return val[prof_idx, level_idx]
            return None

        # ONLY PROCESS NEW CYCLES
        for prof_idx in range(n_prof):
            cycle_num = safe_to_int(get_prof_value('CYCLE_NUMBER', prof_idx), default=0)
            
            # Skip if cycle already exists in database
            if cycle_num <= max_existing_cycle:
                print(f"Skipping cycle {cycle_num} - already exists (max existing: {max_existing_cycle})")
                continue
                
            print(f"Processing NEW cycle {cycle_num}")
            new_cycles_processed += 1
            
            juld_raw = get_prof_value('JULD', prof_idx)
            print(f"Profile {prof_idx}: Raw JULD = {juld_raw} (type: {type(juld_raw)})")

            # Process each measurement level in this NEW profile
            for level_idx in range(n_levels):
                # Create MetaTech record (same as before)
                mt = MetaTech(
                    float_id=float_id,
                    cycle_number=cycle_num,
                    level=level_idx,
                    
                    # Meta fields (same for all measurements)
                    platform_number=to_str(meta_info.get('PLATFORM_NUMBER')),
                    platform_type=to_str(meta_info.get('PLATFORM_TYPE')),
                    float_serial_no=to_str(meta_info.get('FLOAT_SERIAL_NO')),
                    wmo_inst_type=to_str(meta_info.get('WMO_INST_TYPE')),
                    project_name=to_str(meta_info.get('PROJECT_NAME')),
                    data_centre=to_str(meta_info.get('DATA_CENTRE')),
                    pi_name=to_str(meta_info.get('PI_NAME')),
                    launch_date=parse_argo_datetime(meta_info.get('LAUNCH_DATE')),
                    launch_latitude=safe_to_float(meta_info.get('LAUNCH_LATITUDE')),
                    launch_longitude=safe_to_float(meta_info.get('LAUNCH_LONGITUDE')),
                    start_date=parse_argo_datetime(meta_info.get('START_DATE')),
                    sensor=to_str(meta_info.get('SENSOR')),
                    sensor_maker=to_str(meta_info.get('SENSOR_MAKER')),
                    sensor_model=to_str(meta_info.get('SENSOR_MODEL')),
                    sensor_serial_no=to_str(meta_info.get('SENSOR_SERIAL_NO')),
                    parameter=to_str(meta_info.get('PARAMETER')),
                    parameter_units=to_str(meta_info.get('PARAMETER_UNITS')),
                    parameter_accuracy=to_str(meta_info.get('PARAMETER_ACCURACY')),
                    parameter_resolution=to_str(meta_info.get('PARAMETER_RESOLUTION')),
                    predeployment_calib_equation=to_str(meta_info.get('PREDEPLOYMENT_CALIB_EQUATION')),
                    predeployment_calib_coefficient=to_str(meta_info.get('PREDEPLOYMENT_CALIB_COEFFICIENT')),
                    predeployment_calib_comment=to_str(meta_info.get('PREDEPLOYMENT_CALIB_COMMENT')),
                    config_parameter_name=to_str(meta_info.get('CONFIG_PARAMETER_NAME')),
                    config_parameter_value=to_str(meta_info.get('CONFIG_PARAMETER_VALUE')),
                    config_mission_number=safe_to_int(meta_info.get('CONFIG_MISSION_NUMBER')),
                    technical_parameter_name=None,
                    technical_parameter_value=None,
                )
                metatech_objects.append(mt)

                # Create Prof record (same as before)
                pr = Prof(
                    metatech=mt,  # Will be linked after bulk_create
                    
                    # Profile identification and metadata
                    direction=to_str(get_prof_value('DIRECTION', prof_idx)),
                    data_mode=to_str(get_prof_value('DATA_MODE', prof_idx)),
                    
                    # Time and location data (profile-level)
                    juld=convert_argo_juld(get_prof_value('JULD', prof_idx)),
                    juld_qc=str(get_prof_value('JULD_QC', prof_idx)) if get_prof_value('JULD_QC', prof_idx) is not None else None,
                    juld_location=convert_argo_juld(get_prof_value('JULD_LOCATION', prof_idx)),
                    latitude=safe_to_float(get_prof_value('LATITUDE', prof_idx)),
                    longitude=safe_to_float(get_prof_value('LONGITUDE', prof_idx)),
                    position_qc=safe_to_int(get_prof_value('POSITION_QC', prof_idx)),
                    positioning_system=to_str(get_prof_value('POSITIONING_SYSTEM', prof_idx)),
                    
                    # Profile quality control flags
                    profile_pres_qc=str(get_prof_value('PROFILE_PRES_QC', prof_idx)) if get_prof_value('PROFILE_PRES_QC', prof_idx) is not None else None,
                    profile_temp_qc=str(get_prof_value('PROFILE_TEMP_QC', prof_idx)) if get_prof_value('PROFILE_TEMP_QC', prof_idx) is not None else None,
                    profile_psal_qc=str(get_prof_value('PROFILE_PSAL_QC', prof_idx)) if get_prof_value('PROFILE_PSAL_QC', prof_idx) is not None else None,
                    
                    # Sampling scheme
                    vertical_sampling_scheme=to_str(get_prof_value('VERTICAL_SAMPLING_SCHEME', prof_idx)),
                    config_mission_number=safe_to_int(get_prof_value('CONFIG_MISSION_NUMBER', prof_idx)),
                    
                    # PRESSURE measurements (level-specific)
                    pres=safe_to_float(get_level_value('PRES', prof_idx, level_idx)),
                    pres_qc=safe_to_int(get_level_value('PRES_QC', prof_idx, level_idx)),
                    pres_adjusted=safe_to_float(get_level_value('PRES_ADJUSTED', prof_idx, level_idx)),
                    pres_adjusted_qc=safe_to_int(get_level_value('PRES_ADJUSTED_QC', prof_idx, level_idx)),
                    pres_adjusted_error=safe_to_float(get_level_value('PRES_ADJUSTED_ERROR', prof_idx, level_idx)),
                    
                    # TEMPERATURE measurements (level-specific)
                    temp=safe_to_float(get_level_value('TEMP', prof_idx, level_idx)),
                    temp_qc=safe_to_int(get_level_value('TEMP_QC', prof_idx, level_idx)),
                    temp_adjusted=safe_to_float(get_level_value('TEMP_ADJUSTED', prof_idx, level_idx)),
                    temp_adjusted_qc=safe_to_int(get_level_value('TEMP_ADJUSTED_QC', prof_idx, level_idx)),
                    temp_adjusted_error=safe_to_float(get_level_value('TEMP_ADJUSTED_ERROR', prof_idx, level_idx)),
                    
                    # SALINITY measurements (level-specific)
                    psal=safe_to_float(get_level_value('PSAL', prof_idx, level_idx)),
                    psal_qc=safe_to_int(get_level_value('PSAL_QC', prof_idx, level_idx)),
                    psal_adjusted=safe_to_float(get_level_value('PSAL_ADJUSTED', prof_idx, level_idx)),
                    psal_adjusted_qc=safe_to_int(get_level_value('PSAL_ADJUSTED_QC', prof_idx, level_idx)),
                    psal_adjusted_error=safe_to_float(get_level_value('PSAL_ADJUSTED_ERROR', prof_idx, level_idx)),
                    
                    # SCIENTIFIC CALIBRATION information (profile-level)
                    scientific_calib_equation=to_str(get_prof_value('SCIENTIFIC_CALIB_EQUATION', prof_idx)),
                    scientific_calib_coefficient=to_str(get_prof_value('SCIENTIFIC_CALIB_COEFFICIENT', prof_idx)),
                    scientific_calib_comment=to_str(get_prof_value('SCIENTIFIC_CALIB_COMMENT', prof_idx)),
                    scientific_calib_date=parse_argo_datetime(get_prof_value('SCIENTIFIC_CALIB_DATE', prof_idx)),
                )
                prof_objects.append(pr)

                # NEW: Create BgChem record for BGC data
                # Use Sprof if available, otherwise fall back to prof_ds
                data_ds = sprof_ds if sprof_ds else prof_ds

                bg = BgChem(
                    prof=pr,  # Will be linked after bulk_create
                    
                    # Oxygen (DOXY)
                    doxy=safe_to_float(get_level_value('DOXY', prof_idx, level_idx, data_ds)),
                    doxy_qc=safe_to_int(get_level_value('DOXY_QC', prof_idx, level_idx, data_ds)),
                    doxy_adjusted=safe_to_float(get_level_value('DOXY_ADJUSTED', prof_idx, level_idx, data_ds)),
                    doxy_adjusted_qc=safe_to_int(get_level_value('DOXY_ADJUSTED_QC', prof_idx, level_idx, data_ds)),
                    doxy_adjusted_error=safe_to_float(get_level_value('DOXY_ADJUSTED_ERROR', prof_idx, level_idx, data_ds)),
                    
                    # Chlorophyll-a (CHLA)
                    chla=safe_to_float(get_level_value('CHLA', prof_idx, level_idx, data_ds)),
                    chla_qc=safe_to_int(get_level_value('CHLA_QC', prof_idx, level_idx, data_ds)),
                    chla_adjusted=safe_to_float(get_level_value('CHLA_ADJUSTED', prof_idx, level_idx, data_ds)),
                    chla_adjusted_qc=safe_to_int(get_level_value('CHLA_ADJUSTED_QC', prof_idx, level_idx, data_ds)),
                    chla_adjusted_error=safe_to_float(get_level_value('CHLA_ADJUSTED_ERROR', prof_idx, level_idx, data_ds)),
                    
                    # Chlorophyll Fluorescence (CHLA_FLUORESCENCE)
                    chla_fluorescence=safe_to_float(get_level_value('CHLA_FLUORESCENCE', prof_idx, level_idx, data_ds)),
                    chla_fluorescence_qc=safe_to_int(get_level_value('CHLA_FLUORESCENCE_QC', prof_idx, level_idx, data_ds)),
                    chla_fluorescence_adjusted=safe_to_float(get_level_value('CHLA_FLUORESCENCE_ADJUSTED', prof_idx, level_idx, data_ds)),
                    chla_fluorescence_adjusted_qc=safe_to_int(get_level_value('CHLA_FLUORESCENCE_ADJUSTED_QC', prof_idx, level_idx, data_ds)),
                    chla_fluorescence_adjusted_error=safe_to_float(get_level_value('CHLA_FLUORESCENCE_ADJUSTED_ERROR', prof_idx, level_idx, data_ds)),
                    
                    # Backscatter at 700nm (BBP700)
                    bbp700=safe_to_float(get_level_value('BBP700', prof_idx, level_idx, data_ds)),
                    bbp700_qc=safe_to_int(get_level_value('BBP700_QC', prof_idx, level_idx, data_ds)),
                    bbp700_adjusted=safe_to_float(get_level_value('BBP700_ADJUSTED', prof_idx, level_idx, data_ds)),
                    bbp700_adjusted_qc=safe_to_int(get_level_value('BBP700_ADJUSTED_QC', prof_idx, level_idx, data_ds)),
                    bbp700_adjusted_error=safe_to_float(get_level_value('BBP700_ADJUSTED_ERROR', prof_idx, level_idx, data_ds)),
                    
                    # Colored Dissolved Organic Matter (CDOM)
                    cdom=safe_to_float(get_level_value('CDOM', prof_idx, level_idx, data_ds)),
                    cdom_qc=safe_to_int(get_level_value('CDOM_QC', prof_idx, level_idx, data_ds)),
                    cdom_adjusted=safe_to_float(get_level_value('CDOM_ADJUSTED', prof_idx, level_idx, data_ds)),
                    cdom_adjusted_qc=safe_to_int(get_level_value('CDOM_ADJUSTED_QC', prof_idx, level_idx, data_ds)),
                    cdom_adjusted_error=safe_to_float(get_level_value('CDOM_ADJUSTED_ERROR', prof_idx, level_idx, data_ds)),
                    
                    # pH (PH_IN_SITU_TOTAL)
                    ph_in_situ_total=safe_to_float(get_level_value('PH_IN_SITU_TOTAL', prof_idx, level_idx, data_ds)),
                    ph_in_situ_total_qc=safe_to_int(get_level_value('PH_IN_SITU_TOTAL_QC', prof_idx, level_idx, data_ds)),
                    ph_in_situ_total_adjusted=safe_to_float(get_level_value('PH_IN_SITU_TOTAL_ADJUSTED', prof_idx, level_idx, data_ds)),
                    ph_in_situ_total_adjusted_qc=safe_to_int(get_level_value('PH_IN_SITU_TOTAL_ADJUSTED_QC', prof_idx, level_idx, data_ds)),
                    ph_in_situ_total_adjusted_error=safe_to_float(get_level_value('PH_IN_SITU_TOTAL_ADJUSTED_ERROR', prof_idx, level_idx, data_ds)),
                    
                    # Nitrate (NITRATE)
                    nitrate=safe_to_float(get_level_value('NITRATE', prof_idx, level_idx, data_ds)),
                    nitrate_qc=safe_to_int(get_level_value('NITRATE_QC', prof_idx, level_idx, data_ds)),
                    nitrate_adjusted=safe_to_float(get_level_value('NITRATE_ADJUSTED', prof_idx, level_idx, data_ds)),
                    nitrate_adjusted_qc=safe_to_int(get_level_value('NITRATE_ADJUSTED_QC', prof_idx, level_idx, data_ds)),
                    nitrate_adjusted_error=safe_to_float(get_level_value('NITRATE_ADJUSTED_ERROR', prof_idx, level_idx, data_ds))
                )
                bgchem_objects.append(bg)

        # Only bulk insert if we have new data
        if metatech_objects:
            chunk_size = 2000
            print(f"Inserting {len(metatech_objects)} NEW MetaTech records...")
            
            # FIRST: Insert MetaTech objects and get their IDs
            for i in range(0, len(metatech_objects), chunk_size):
                MetaTech.objects.bulk_create(metatech_objects[i:i+chunk_size], 
                                            ignore_conflicts=True, 
                                            batch_size=chunk_size)
            
            # SECOND: Get the saved MetaTech objects with their IDs in proper order
            saved_metatech = MetaTech.objects.filter(
                float_id=float_id,
                cycle_number__gt=max_existing_cycle  # Only get the new ones we just inserted
            ).order_by('cycle_number', 'level')  # Ensure proper ordering
            
            # THIRD: Link Prof objects to the saved MetaTech objects
            print(f"Linking {len(prof_objects)} Prof records to saved MetaTech...")
            for i, prof_obj in enumerate(prof_objects):
                if i < len(saved_metatech):
                    prof_obj.metatech = saved_metatech[i]  # Link to actual saved object with ID
            
            # FOURTH: Now insert Prof objects
            print(f"Inserting {len(prof_objects)} NEW Prof records...")
            for i in range(0, len(prof_objects), chunk_size):
                Prof.objects.bulk_create(prof_objects[i:i+chunk_size], 
                                        ignore_conflicts=True, 
                                        batch_size=chunk_size)

            # NEW: FIFTH: Get the saved Prof objects with their IDs in proper order
            saved_prof = Prof.objects.filter(
                metatech__float_id=float_id,
                metatech__cycle_number__gt=max_existing_cycle  # Only get the new ones
            ).order_by('metatech__cycle_number', 'metatech__level')  # Ensure proper ordering
            
            # NEW: SIXTH: Link BgChem objects to the saved Prof objects
            print(f"Linking {len(bgchem_objects)} BgChem records to saved Prof...")
            for i, bg_obj in enumerate(bgchem_objects):
                if i < len(saved_prof):
                    bg_obj.prof = saved_prof[i]  # Link to actual saved Prof object with ID
            
            # NEW: SEVENTH: Now insert BgChem objects
            print(f"Inserting {len(bgchem_objects)} NEW BgChem records...")
            for i in range(0, len(bgchem_objects), chunk_size):
                BgChem.objects.bulk_create(bgchem_objects[i:i+chunk_size], 
                                          ignore_conflicts=True, 
                                          batch_size=chunk_size)

            # VERIFY: Check what was actually inserted
            verification = MetaTech.objects.filter(
                float_id=float_id,
                cycle_number__gt=max_existing_cycle
            ).order_by('cycle_number', 'level')
            
            inserted_cycles = list(set([obj.cycle_number for obj in verification]))
            print(f"SUCCESS! Added cycles {sorted(inserted_cycles)} for float {float_id}")
            print(f"Total new measurements: {len(verification)} (cycles × levels)")
            
        else:
            print(f"No new cycles found for float {float_id} - database is up to date!")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        try:
            prof_ds.close()
            meta_ds.close() 
            tech_ds.close()
        except:
            pass



import os

import os

def process_all_floats(main_dir):
    """Process all floats inside subfolders of main_dir, handling missing files gracefully"""
    float_ids = sorted([d for d in os.listdir(main_dir) if os.path.isdir(os.path.join(main_dir, d))])
    print(f"Found {len(float_ids)} float folders: {float_ids}")

    for fid in float_ids:
        print(f"\n=== Processing float {fid} ===")
        float_dir = os.path.join(main_dir, fid)

        # Build all possible file paths
        prof_path = os.path.join(float_dir, f"{fid}_prof.nc")
        meta_path = os.path.join(float_dir, f"{fid}_meta.nc")
        tech_path = os.path.join(float_dir, f"{fid}_tech.nc")
        sprof_path = os.path.join(float_dir, f"{fid}_Sprof.nc")

        # Only pass files that exist; else pass None
        prof_path = prof_path if os.path.exists(prof_path) else None
        meta_path = meta_path if os.path.exists(meta_path) else None
        tech_path = tech_path if os.path.exists(tech_path) else None
        sprof_path = sprof_path if os.path.exists(sprof_path) else None

        if not any([prof_path, meta_path, tech_path, sprof_path]):
            print(f"⚠️ Skipping {fid}, no files found.")
            continue

        existing_files = [f for f in [prof_path, meta_path, tech_path, sprof_path] if f is not None]
        print(f"Processing files: {existing_files}")

        # Call function with positional arguments only
        extract_selected_argo_data_to_db(prof_path, meta_path, tech_path, sprof_path)


# Usage
if __name__ == '__main__':
    base_dir = r"C:\Users\balas\Desktop\argo\argo_downloads"
    process_all_floats(base_dir)
