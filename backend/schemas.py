from pydantic import BaseModel, Field


class CallRequest(BaseModel):
    phone_number: str = Field("", description="Phone number (for display/context, not dialed in demo mode)")
    patient_name: str = Field(..., description="Name of the patient")
    appointment_date: str = Field(..., description="Date of the appointment (e.g. 'Monday, June 15th')")
    appointment_time: str = Field(..., description="Time of the appointment (e.g. '2:30 PM')")
    doctor_name: str = Field(..., description="Name of the doctor")


class CallResponse(BaseModel):
    status: str
    room_name: str
    token: str
    livekit_url: str
