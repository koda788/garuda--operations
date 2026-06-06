import os
import json
import random
from datetime import datetime, timedelta

import discord
from discord.ext import tasks
from discord import option
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
CLIENT_ID = os.getenv("CLIENT_ID")
GUILD_ID = int(os.getenv("GUILD_ID"))

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = discord.Bot(intents=intents)

PRESET_FILE = "presets.json"
WARNINGS_FILE = "warnings.json"

STATUSES = [
    ("Watching operations", discord.ActivityType.watching),
    ("Planning flights", discord.ActivityType.playing),
    ("Monitoring comms", discord.ActivityType.watching),
    ("Running air traffic control", discord.ActivityType.playing),
    ("Coordinating ground crew", discord.ActivityType.watching),
    ("Tracking flight paths", discord.ActivityType.watching),
    ("Scheduling departures", discord.ActivityType.playing),
    ("Overseeing logistics", discord.ActivityType.watching),
    ("Briefing mission teams", discord.ActivityType.playing),
    ("Managing flight operations", discord.ActivityType.watching),
]


# -----------------------------
# PRESET SYSTEM
# -----------------------------

def load_presets():
    if not os.path.exists(PRESET_FILE):
        with open(PRESET_FILE, "w") as f:
            json.dump({}, f)
    with open(PRESET_FILE, "r") as f:
        return json.load(f)


def save_presets(data):
    with open(PRESET_FILE, "w") as f:
        json.dump(data, f, indent=4)


# -----------------------------
# WARNINGS SYSTEM
# -----------------------------

def load_warnings():
    if not os.path.exists(WARNINGS_FILE):
        with open(WARNINGS_FILE, "w") as f:
            json.dump({}, f)
    with open(WARNINGS_FILE, "r") as f:
        return json.load(f)


def save_warnings(data):
    with open(WARNINGS_FILE, "w") as f:
        json.dump(data, f, indent=4)


# -----------------------------
# ROTATING STATUS
# -----------------------------

@tasks.loop(minutes=1)
async def rotate_status():
    status_text, activity_type = random.choice(STATUSES)
    activity = discord.Activity(type=activity_type, name=status_text)
    await bot.change_presence(status=discord.Status.online, activity=activity)


# -----------------------------
# BOT READY
# -----------------------------

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    rotate_status.start()
    print("Bot is ready.")


# -----------------------------
# MODERATION COMMANDS
# -----------------------------

@bot.slash_command(guild_ids=[GUILD_ID], name="ban", description="Ban a member")
@discord.default_permissions(ban_members=True)
@option("member", discord.Member, description="Member to ban")
@option("reason", str, description="Reason for ban", required=False)
async def ban(ctx: discord.ApplicationContext, member: discord.Member, reason: str = "No reason provided"):
    await member.ban(reason=reason)
    await ctx.respond(f"✅ Banned {member.mention} — {reason}")


@bot.slash_command(guild_ids=[GUILD_ID], name="kick", description="Kick a member")
@discord.default_permissions(kick_members=True)
@option("member", discord.Member, description="Member to kick")
@option("reason", str, description="Reason for kick", required=False)
async def kick(ctx: discord.ApplicationContext, member: discord.Member, reason: str = "No reason provided"):
    await member.kick(reason=reason)
    await ctx.respond(f"✅ Kicked {member.mention} — {reason}")


@bot.slash_command(guild_ids=[GUILD_ID], name="timeout", description="Timeout a member")
@discord.default_permissions(moderate_members=True)
@option("member", discord.Member, description="Member to timeout")
@option("minutes", int, description="Duration in minutes")
@option("reason", str, description="Reason for timeout", required=False)
async def timeout(ctx: discord.ApplicationContext, member: discord.Member, minutes: int, reason: str = "No reason provided"):
    duration = discord.utils.utcnow() + timedelta(minutes=minutes)
    await member.edit(timed_out_until=duration, reason=reason)
    await ctx.respond(f"⏳ Timed out {member.mention} for {minutes} minutes — {reason}")


@bot.slash_command(guild_ids=[GUILD_ID], name="purge", description="Delete messages")
@discord.default_permissions(manage_messages=True)
@option("amount", int, description="Number of messages to delete")
async def purge(ctx: discord.ApplicationContext, amount: int):
    await ctx.defer(ephemeral=True)
    deleted = await ctx.channel.purge(limit=amount)
    await ctx.followup.send(f"🧹 Deleted {len(deleted)} messages", ephemeral=True)


@bot.slash_command(guild_ids=[GUILD_ID], name="lock", description="Lock the channel")
@discord.default_permissions(manage_channels=True)
async def lock(ctx: discord.ApplicationContext):
    overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
    overwrite.send_messages = False
    await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
    await ctx.respond("🔒 Channel locked")


@bot.slash_command(guild_ids=[GUILD_ID], name="unlock", description="Unlock the channel")
@discord.default_permissions(manage_channels=True)
async def unlock(ctx: discord.ApplicationContext):
    overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
    overwrite.send_messages = True
    await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
    await ctx.respond("🔓 Channel unlocked")


# -----------------------------
# UTILITY COMMANDS
# -----------------------------

@bot.slash_command(guild_ids=[GUILD_ID], name="dm", description="Send a DM to a user")
@discord.default_permissions(manage_messages=True)
@option("member", discord.Member, description="Member to DM")
@option("message", str, description="Message to send")
async def dm(ctx: discord.ApplicationContext, member: discord.Member, message: str):
    await member.send(message)
    await ctx.respond(f"📨 Sent DM to {member.mention}", ephemeral=True)


@bot.slash_command(guild_ids=[GUILD_ID], name="announce", description="Send an announcement")
@discord.default_permissions(manage_messages=True)
@option("message", str, description="Announcement message")
async def announce(ctx: discord.ApplicationContext, message: str):
    await ctx.channel.send(f"📢 **Announcement**\n{message}")
    await ctx.respond("✅ Announcement sent", ephemeral=True)


@bot.slash_command(guild_ids=[GUILD_ID], name="userinfo", description="Get user info")
@option("member", discord.Member, description="Member to look up")
async def userinfo(ctx: discord.ApplicationContext, member: discord.Member):
    joined = member.joined_at.strftime("%d %b %Y") if member.joined_at else "Unknown"
    await ctx.respond(
        f"**User Info — {member}**\n"
        f"ID: {member.id}\n"
        f"Joined: {joined}"
    )


@bot.slash_command(guild_ids=[GUILD_ID], name="serverinfo", description="Get server info")
async def serverinfo(ctx: discord.ApplicationContext):
    guild = ctx.guild
    created = guild.created_at.strftime("%d %b %Y")
    await ctx.respond(
        f"**Server Info — {guild.name}**\n"
        f"Members: {guild.member_count}\n"
        f"Created: {created}"
    )


# -----------------------------
# EVENT COMMAND
# -----------------------------

@bot.slash_command(guild_ids=[GUILD_ID], name="createevent", description="Create a Discord scheduled event (time in IST)")
@discord.default_permissions(manage_events=True)
@option("name", str, description="Event name")
@option("description", str, description="Event description")
@option("date", str, description="Date in YYYY-MM-DD format (e.g. 2025-02-04)")
@option("start_time", str, description="Start time in IST HH:MM 24hr format (e.g. 20:00)")
@option("end_time", str, description="End time in IST HH:MM 24hr format (e.g. 22:00)")
@option("banner_link", str, description="Banner image URL (e.g. Discord image link)", required=False)
@option("game_link", str, description="Game or session link (e.g. https://...)", required=False)
async def createevent(ctx: discord.ApplicationContext, name: str, description: str, date: str, start_time: str, end_time: str, banner_link: str = None, game_link: str = None):
    try:
        ist_start = datetime.strptime(f"{date} {start_time}", "%Y-%m-%d %H:%M")
        ist_end = datetime.strptime(f"{date} {end_time}", "%Y-%m-%d %H:%M")
    except ValueError:
        await ctx.respond(
            "❌ Invalid date or time format. Use YYYY-MM-DD and HH:MM (e.g. 2025-02-04 20:00)",
            ephemeral=True
        )
        return

    utc_start = ist_start - timedelta(hours=5, minutes=30)
    utc_end = ist_end - timedelta(hours=5, minutes=30)

    unix_start = int(utc_start.timestamp())
    unix_end = int(utc_end.timestamp())

    await ctx.defer()

    await ctx.guild.create_scheduled_event(
        name=name,
        description=description,
        start_time=utc_start,
        end_time=utc_end,
        location=game_link or "TBD",
        privacy_level=discord.ScheduledEventPrivacyLevel.guild_only
    )

    lines = [
        f"📅 **{name}**",
        f"{description}",
        "",
        f"📆 Date: <t:{unix_start}:F>",
        f"⏰ Start: <t:{unix_start}:t>",
        f"⏰ End: <t:{unix_end}:t>",
    ]

    if banner_link:
        lines.append(f"\n🖼️ Banner: {banner_link}")
    if game_link:
        lines.append(f"🎮 Session: {game_link}")

    await ctx.followup.send("\n".join(lines))


# -----------------------------
# LIST EVENTS COMMAND
# -----------------------------

@bot.slash_command(guild_ids=[GUILD_ID], name="listevents", description="List all scheduled flights")
async def listevents(ctx: discord.ApplicationContext):
    await ctx.defer()

    events = await ctx.guild.fetch_scheduled_events()

    now_utc = datetime.utcnow()
    today_start = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    todays = []
    upcoming = []

    for event in events:
        start = event.start_time.replace(tzinfo=None)
        unix = int((start - datetime(1970, 1, 1)).total_seconds())
        entry = f"  {event.name} — <t:{unix}:F>"

        if today_start <= start < today_end:
            todays.append(entry)
        elif start >= today_end:
            upcoming.append(entry)

    today_section = "\n".join(todays) if todays else "  No flights scheduled for today."
    upcoming_section = "\n".join(upcoming) if upcoming else "  No upcoming flights scheduled."

    message = (
        "**Flights Scheduled**\n\n"
        "TODAY'S FLIGHTS\n"
        f"{today_section}\n\n"
        "UPCOMING FLIGHTS\n"
        f"{upcoming_section}"
    )

    await ctx.followup.send(message)


# -----------------------------
# DELETE EVENT COMMAND
# -----------------------------

@bot.slash_command(guild_ids=[GUILD_ID], name="deleteevent", description="Delete a scheduled event by name")
@discord.default_permissions(manage_events=True)
@option("name", str, description="Name of the event to delete")
async def deleteevent(ctx: discord.ApplicationContext, name: str):
    await ctx.defer(ephemeral=True)

    events = await ctx.guild.fetch_scheduled_events()
    match = discord.utils.find(lambda e: e.name.lower() == name.lower(), events)

    if match is None:
        await ctx.followup.send(f"No event found with the name '{name}'", ephemeral=True)
        return

    await match.delete()
    await ctx.followup.send(f"Event '{match.name}' has been deleted", ephemeral=True)


# -----------------------------
# PRESET COMMANDS
# -----------------------------

@bot.slash_command(guild_ids=[GUILD_ID], name="addpreset", description="Add a preset message")
@discord.default_permissions(manage_messages=True)
@option("name", str, description="Preset name")
@option("message", str, description="Preset message content")
async def addpreset(ctx: discord.ApplicationContext, name: str, message: str):
    presets = load_presets()
    presets[name] = message
    save_presets(presets)
    await ctx.respond(f"✅ Preset '{name}' saved")


@bot.slash_command(guild_ids=[GUILD_ID], name="preset", description="Send a preset message")
@option("name", str, description="Preset name")
async def preset(ctx: discord.ApplicationContext, name: str):
    presets = load_presets()
    if name not in presets:
        await ctx.respond("❌ Preset not found", ephemeral=True)
        return
    await ctx.channel.send(presets[name])
    await ctx.respond("✅ Preset sent", ephemeral=True)


@bot.slash_command(guild_ids=[GUILD_ID], name="listpresets", description="List all presets")
async def listpresets(ctx: discord.ApplicationContext):
    presets = load_presets()
    if not presets:
        await ctx.respond("No presets saved")
        return
    preset_names = "\n".join(presets.keys())
    await ctx.respond(f"📋 Presets:\n{preset_names}")


@bot.slash_command(guild_ids=[GUILD_ID], name="removepreset", description="Remove a preset")
@discord.default_permissions(manage_messages=True)
@option("name", str, description="Preset name to remove")
async def removepreset(ctx: discord.ApplicationContext, name: str):
    presets = load_presets()
    if name not in presets:
        await ctx.respond("❌ Preset not found", ephemeral=True)
        return
    del presets[name]
    save_presets(presets)
    await ctx.respond(f"🗑️ Removed preset '{name}'")


# -----------------------------
# WARNING COMMANDS
# -----------------------------

@bot.slash_command(guild_ids=[GUILD_ID], name="warn", description="Warn a member")
@discord.default_permissions(manage_messages=True)
@option("member", discord.Member, description="Member to warn")
@option("reason", str, description="Reason for warning", required=False)
async def warn(ctx: discord.ApplicationContext, member: discord.Member, reason: str = "No reason provided"):
    warnings = load_warnings()
    user_id = str(member.id)

    if user_id not in warnings:
        warnings[user_id] = []

    warnings[user_id].append({
        "reason": reason,
        "issued_by": str(ctx.author),
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    })

    save_warnings(warnings)
    count = len(warnings[user_id])

    await ctx.respond(
        f"⚠️ **Warning issued** to {member.mention}\n"
        f"Reason: {reason}\n"
        f"Total warnings: {count}"
    )

    try:
        await member.send(
            f"⚠️ You have been warned in **{ctx.guild.name}**\n"
            f"Reason: {reason}\n"
            f"Total warnings: {count}"
        )
    except discord.Forbidden:
        pass


@bot.slash_command(guild_ids=[GUILD_ID], name="warnings", description="View warnings for a member")
@discord.default_permissions(manage_messages=True)
@option("member", discord.Member, description="Member to check")
async def warnings(ctx: discord.ApplicationContext, member: discord.Member):
    warn_data = load_warnings()
    user_id = str(member.id)

    if user_id not in warn_data or not warn_data[user_id]:
        await ctx.respond(f"✅ {member.mention} has no warnings", ephemeral=True)
        return

    user_warnings = warn_data[user_id]
    lines = [f"⚠️ **Warnings for {member}** ({len(user_warnings)} total)\n"]

    for i, w in enumerate(user_warnings, start=1):
        lines.append(f"**#{i}** — {w['timestamp']}\nReason: {w['reason']} | By: {w['issued_by']}")

    await ctx.respond("\n".join(lines))


@bot.slash_command(guild_ids=[GUILD_ID], name="clearwarnings", description="Clear all warnings for a member")
@discord.default_permissions(manage_messages=True)
@option("member", discord.Member, description="Member to clear warnings for")
async def clearwarnings(ctx: discord.ApplicationContext, member: discord.Member):
    warnings_data = load_warnings()
    user_id = str(member.id)

    if user_id not in warnings_data or not warnings_data[user_id]:
        await ctx.respond(f"✅ {member.mention} has no warnings to clear", ephemeral=True)
        return

    count = len(warnings_data[user_id])
    warnings_data[user_id] = []
    save_warnings(warnings_data)

    await ctx.respond(f"🗑️ Cleared {count} warning(s) for {member.mention}")


bot.run(TOKEN)
