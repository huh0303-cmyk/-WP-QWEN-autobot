"""Append missing future playlist slots; preserve existing rows/claims and weekly cap."""
import datetime as dt
import hashlib
import random
from automation_hub.youtube_registry import load_channels
from automation_hub.youtube_calendar import KST, TAB, READY, channel_key

HEADERS = ['schedule_id','planned_at_kst','platform','channel_site','destination_url',
           'language','golden_keyword_candidate','planned_title_direction','content_format',
           'source_asset_plan','dependency','quality_gate','current_status','review_or_output_url','notes']
# These strings become the public video title/description topic, so they must
# read naturally to viewers (no internal words such as "owner-approved").
TOPICS = {'globalmusic':'Multilingual acoustic love songs',
          'healing':'Natural rain and forest ambience',
          'starbucks':'Warm cafe jazz playlist',
          'mbb':'Calm classical music for a quiet evening',
          'kpop':'Korean pop discovery playlist'}


def planned_rows(existing, today, channels):
    output=[]
    for channel in channels:
        dates=set()
        for row in existing:
            if len(row)>3 and str(row[2]).startswith('YouTube') and channel_key(row[3])==channel.channel_key:
                try: dates.add(dt.date.fromisoformat(str(row[1])[:10]))
                except ValueError: raise RuntimeError('Invalid existing playlist date; no append')
        # Three distributed weekdays, with cyclic gaps 2/2/3. The initial
        # weekday offset is channel-seeded; each date gets a fresh random clock.
        offset=int(hashlib.sha256(channel.channel_key.encode()).hexdigest()[:8],16)%7
        weekdays={offset,(offset+2)%7,(offset+4)%7}
        for day in (today+dt.timedelta(days=i) for i in range(1,14)):
            if day.weekday() not in weekdays or day in dates: continue
            if any(abs((day-other).days)<channel.interval_days_min for other in dates): continue
            if sum(other.isocalendar()[:2]==day.isocalendar()[:2] for other in dates)>=3: continue
            rng=random.Random(f'playlist:{channel.channel_key}:{day}')
            minute=rng.randrange(channel.allowed_hour_start*60,(channel.allowed_hour_end+1)*60)
            if minute%5==0: minute+=1
            title=TOPICS[channel.channel_key]
            output.append([f'CAL-PLAYLIST-{channel.channel_key.upper()}-{day}',
                f'{day} {minute//60:02}:{minute%60:02} KST','YouTube Playlist',channel.channel_key,
                'https://www.youtube.com/channel/'+channel.channel_id,channel.language,title,title,
                'Channel-specific playlist','Verified owner music and approved visuals; no new paid services',
                'Exact OAuth identity, music rights, render and public-readback gates required',
                'Existing channel-specific production QA',READY,'','[playlist-future-plan] not publication'])
            dates.add(day)
    return output


def seed(service, spreadsheet_id, enabled):
    values=service.spreadsheets().values().get(spreadsheetId=spreadsheet_id,range=f"'{TAB}'!A1:O").execute().get('values',[])
    if not values or values[0]!=HEADERS: raise RuntimeError('Playlist calendar header mismatch; no append')
    channels=[row for row in load_channels() if row.channel_type=='playlist' and row.enabled and row.channel_key in enabled]
    additions=planned_rows(values[1:],dt.datetime.now(KST).date(),channels)
    if additions:
        service.spreadsheets().values().append(spreadsheetId=spreadsheet_id,range=f"'{TAB}'!A:O",
            valueInputOption='RAW',insertDataOption='INSERT_ROWS',body={'values':additions}).execute()
    print(f'PLAYLIST_CALENDAR_SEEDED count={len(additions)}; publication_attempted=false')
    return len(additions)
