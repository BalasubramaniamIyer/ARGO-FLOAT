from django.db import models

class MetaTech(models.Model):
    id = models.BigAutoField(primary_key=True)  # Auto-incrementing PK for large data
    float_id = models.CharField(max_length=50)  # E.g., '6990608'
    cycle_number = models.IntegerField()  # From prof/tech
    level = models.IntegerField(null=True, blank=True)  # Depth level (if applicable)

    # Meta fields (duplicated per cycle/level)
    platform_number = models.CharField(max_length=50, null=True)
    platform_type = models.CharField(max_length=100, null=True)
    float_serial_no = models.CharField(max_length=100, null=True)
    wmo_inst_type = models.CharField(max_length=50, null=True)
    project_name = models.CharField(max_length=255, null=True)
    data_centre = models.CharField(max_length=100, null=True)
    pi_name = models.CharField(max_length=255, null=True)
    launch_date = models.DateTimeField(null=True)
    launch_latitude = models.FloatField(null=True)
    launch_longitude = models.FloatField(null=True)
    start_date = models.DateTimeField(null=True)
    sensor = models.CharField(max_length=255, null=True)
    sensor_maker = models.CharField(max_length=255, null=True)
    sensor_model = models.CharField(max_length=255, null=True)
    sensor_serial_no = models.CharField(max_length=100, null=True)
    parameter = models.CharField(max_length=255, null=True)
    parameter_units = models.CharField(max_length=100, null=True)
    parameter_accuracy = models.CharField(max_length=100, null=True)
    parameter_resolution = models.CharField(max_length=100, null=True)
    predeployment_calib_equation = models.TextField(null=True)
    predeployment_calib_coefficient = models.TextField(null=True)
    predeployment_calib_comment = models.TextField(null=True)
    config_parameter_name = models.CharField(max_length=255, null=True)
    config_parameter_value = models.CharField(max_length=255, null=True)
    config_mission_number = models.IntegerField(null=True)

    # Tech fields
    technical_parameter_name = models.CharField(max_length=255, null=True)
    technical_parameter_value = models.CharField(max_length=255, null=True)

    class Meta:
        indexes = [models.Index(fields=['float_id', 'cycle_number', 'level'])]  # For fast queries
        unique_together = ['float_id', 'cycle_number', 'level']  # Prevent duplicates

class Prof(models.Model):
    metatech = models.ForeignKey(MetaTech, on_delete=models.CASCADE, related_name='profs')  # Link to MetaTech

    # Prof fields
    direction = models.CharField(max_length=10, null=True)
    data_mode = models.CharField(max_length=10, null=True)
    juld = models.DateTimeField(null=True, blank=True)  # Convert JULD to proper datetime
    juld_qc = models.CharField(max_length=10, null=True, blank=True)  # varchar instead of int
    juld_location = models.DateTimeField(null=True, blank=True)  # Convert to datetime instead of float

    latitude = models.FloatField(null=True)
    longitude = models.FloatField(null=True)
    position_qc = models.IntegerField(null=True)
    positioning_system = models.CharField(max_length=100, null=True)

    # Change these fields from IntegerField to CharField (varchar equivalent)
    profile_pres_qc = models.CharField(max_length=10, null=True, blank=True)  # varchar
    profile_temp_qc = models.CharField(max_length=10, null=True, blank=True)  # varchar  
    profile_psal_qc = models.CharField(max_length=10, null=True, blank=True)  # varchar

    vertical_sampling_scheme = models.TextField(null=True)
    config_mission_number = models.IntegerField(null=True)

    # Added core measurements (e.g., PRES, TEMP, PSAL and their variants)
    pres = models.FloatField(null=True)
    pres_qc = models.IntegerField(null=True)
    pres_adjusted = models.FloatField(null=True)
    pres_adjusted_qc = models.IntegerField(null=True)
    pres_adjusted_error = models.FloatField(null=True)
    temp = models.FloatField(null=True)
    temp_qc = models.IntegerField(null=True)
    temp_adjusted = models.FloatField(null=True)
    temp_adjusted_qc = models.IntegerField(null=True)
    temp_adjusted_error = models.FloatField(null=True)
    psal = models.FloatField(null=True)
    psal_qc = models.IntegerField(null=True)
    psal_adjusted = models.FloatField(null=True)
    psal_adjusted_qc = models.IntegerField(null=True)
    psal_adjusted_error = models.FloatField(null=True)
    scientific_calib_equation = models.TextField(null=True)
    scientific_calib_coefficient = models.TextField(null=True)
    scientific_calib_comment = models.TextField(null=True)
    scientific_calib_date = models.DateTimeField(null=True)

class BgChem(models.Model):
    prof = models.ForeignKey(Prof, on_delete=models.CASCADE, related_name='bg_chems')  # FK to Prof (links to core data)

    # Oxygen (DOXY)
    doxy = models.FloatField(null=True)
    doxy_qc = models.IntegerField(null=True)
    doxy_adjusted = models.FloatField(null=True)
    doxy_adjusted_qc = models.IntegerField(null=True)
    doxy_adjusted_error = models.FloatField(null=True)

    # Chlorophyll-a (CHLA)
    chla = models.FloatField(null=True)
    chla_qc = models.IntegerField(null=True)
    chla_adjusted = models.FloatField(null=True)
    chla_adjusted_qc = models.IntegerField(null=True)
    chla_adjusted_error = models.FloatField(null=True)

    # Chlorophyll Fluorescence (CHLA_FLUORESCENCE)
    chla_fluorescence = models.FloatField(null=True)
    chla_fluorescence_qc = models.IntegerField(null=True)
    chla_fluorescence_adjusted = models.FloatField(null=True)
    chla_fluorescence_adjusted_qc = models.IntegerField(null=True)
    chla_fluorescence_adjusted_error = models.FloatField(null=True)

    # Backscatter at 700nm (BBP700)
    bbp700 = models.FloatField(null=True)
    bbp700_qc = models.IntegerField(null=True)
    bbp700_adjusted = models.FloatField(null=True)
    bbp700_adjusted_qc = models.IntegerField(null=True)
    bbp700_adjusted_error = models.FloatField(null=True)

    # Colored Dissolved Organic Matter (CDOM)
    cdom = models.FloatField(null=True)
    cdom_qc = models.IntegerField(null=True)
    cdom_adjusted = models.FloatField(null=True)
    cdom_adjusted_qc = models.IntegerField(null=True)
    cdom_adjusted_error = models.FloatField(null=True)

    # pH (PH_IN_SITU_TOTAL)
    ph_in_situ_total = models.FloatField(null=True)
    ph_in_situ_total_qc = models.IntegerField(null=True)
    ph_in_situ_total_adjusted = models.FloatField(null=True)
    ph_in_situ_total_adjusted_qc = models.IntegerField(null=True)
    ph_in_situ_total_adjusted_error = models.FloatField(null=True)

    # Nitrate (NITRATE)
    nitrate = models.FloatField(null=True)
    nitrate_qc = models.IntegerField(null=True)
    nitrate_adjusted = models.FloatField(null=True)
    nitrate_adjusted_qc = models.IntegerField(null=True)
    nitrate_adjusted_error = models.FloatField(null=True)

    class Meta:
        indexes = [models.Index(fields=['prof'])]  # For fast queries
