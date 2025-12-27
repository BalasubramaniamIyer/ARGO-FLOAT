import google.generativeai as genai

# Replace with your actual Gemini API key from Google AI Studio
GEMINI_API_KEY = 'AIzaSyDFt3Qq5-0cWXqE3E1CcARfbQCZZ_35JUo'
genai.configure(api_key=GEMINI_API_KEY)

# Updated DATA_CONTENT with the latest metadata and profile data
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
    # Set up the model
    model = genai.GenerativeModel('gemini-1.5-flash')  # You can change to other models if available
    
    # Prompt for Gemini to generate a summary based on the fixed data
    prompt = f"""
    You are a chatbot summarizing oceanographic data. The user asked: '{user_query}'.
    
    Based on this data:
    {DATA_CONTENT}
    
    Provide a simple to understand human readable messages concise summary in a few sentences, focusing on average values, last few depth levels, and cycle numbers. Include key measurements like temperature, pressure, and salinity.
    """
    
    response = model.generate_content(prompt)
    return response.text.strip()

# Simple chatbot loop
def chatbot():
    print("Fake Chatbot (using Gemini API): Ask me anything about the data (type 'exit' to quit).")
    while True:
        user_input = input("You: ")
        if user_input.lower() == 'exit':
            break
        summary = generate_summary(user_input)
        print("Chatbot:", summary)

# Run the chatbot
if __name__ == "__main__":
    chatbot()
