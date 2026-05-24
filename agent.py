"""LiveKit Voice Agent — Appointment Reminder.

This is the LiveKit Agents worker that runs the voice AI pipeline.
Run with: python agent.py dev
"""

import json
import logging

from dotenv import load_dotenv
from livekit.agents import Agent, AgentSession, JobContext, RunContext, AgentServer, cli, function_tool
from livekit.plugins import openai
from livekit.plugins.openai.realtime.realtime_model import TurnDetection

from backend.prompts import build_system_prompt

load_dotenv()
logger = logging.getLogger(__name__)


class AppointmentAgent(Agent):
    """Voice agent for appointment reminder calls."""

    def __init__(self, call_context: dict):
        instructions = build_system_prompt(call_context)
        super().__init__(instructions=instructions)
        self.call_context = call_context

    @function_tool()
    async def confirm_appointment(self, ctx: RunContext):
        """Call this when the patient confirms they will attend the appointment."""
        logger.info(f"✓ Appointment CONFIRMED for {self.call_context.get('patient_name')}")
        return "Appointment confirmed successfully. Let the patient know they're all set."

    @function_tool()
    async def reschedule_appointment(self, ctx: RunContext, preferred_date: str, preferred_time: str):
        """Call this when the patient wants to reschedule their appointment to a different date or time.

        Args:
            preferred_date: The patient's preferred new date (e.g., 'next Monday', 'June 15th').
            preferred_time: The patient's preferred new time (e.g., '2pm', 'morning', 'after 3').
        """
        logger.info(f"↻ Appointment RESCHEDULE requested: {preferred_date} at {preferred_time}")
        return f"Reschedule request noted for {preferred_date} at {preferred_time}. Tell the patient the scheduling team will confirm availability and call them back."

    @function_tool()
    async def cancel_appointment(self, ctx: RunContext, reason: str = ""):
        """Call this when the patient wants to cancel their appointment entirely.

        Args:
            reason: The reason for cancellation, if the patient provided one.
        """
        logger.info(f"✗ Appointment CANCELLED. Reason: {reason or 'not provided'}")
        return "Appointment cancelled. Let the patient know they can call back anytime to rebook."

    @function_tool()
    async def end_call(self, ctx: RunContext):
        """Call this to end the phone call after the conversation is complete. Always say goodbye before calling this."""
        logger.info("☎ Call ending gracefully")
        return "Call ended. Say a final goodbye."


server = AgentServer()


@server.rtc_session(agent_name="appointment-agent")
async def entrypoint(ctx: JobContext):
    """Entry point when the agent is dispatched to a room."""
    # Parse call context from job metadata
    call_context = {}
    if ctx.job.metadata:
        try:
            call_context = json.loads(ctx.job.metadata)
        except json.JSONDecodeError:
            logger.warning("Failed to parse job metadata as JSON")

    # Default context for console/dev mode testing
    if not call_context:
        call_context = {
            "patient_name": "John Smith",
            "appointment_date": "Monday, June 15th",
            "appointment_time": "2:30 PM",
            "doctor_name": "Johnson",
        }

    logger.info(f"Agent started with context: {call_context}")

    # Create session with OpenAI Realtime (speech-to-speech)
    session = AgentSession(
        llm=openai.realtime.RealtimeModel(
            voice="alloy",
            temperature=0.7,
            turn_detection=TurnDetection(
                type="server_vad",
                threshold=0.5,
                prefix_padding_ms=300,
                silence_duration_ms=600,
            ),
        ),
    )

    # Create agent with appointment context
    agent = AppointmentAgent(call_context)

    # Start the session
    await session.start(agent=agent, room=ctx.room)

    # Generate initial greeting
    await session.generate_reply(
        instructions="Greet the patient. Start by saying hello and asking if you're speaking with the patient."
    )


if __name__ == "__main__":
    cli.run_app(server)
