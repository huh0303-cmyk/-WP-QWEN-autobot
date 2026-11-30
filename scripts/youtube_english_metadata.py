"""Owner's English title/description requirements for private YouTube uploads."""
import re
import random


def validate_metadata(title, description):
    if not 1 <= len(title.strip()) <= 100:
        raise ValueError('English YouTube title must contain 1–100 characters')
    if not 800 <= len(description.strip()) <= 1200:
        raise ValueError('English description must contain 800–1200 characters; target 1000')
    if re.search(r'[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]', title + description):
        raise ValueError('Translate title and description into English before upload')
    words = set(re.findall(r'[a-z]+', description.lower()))
    if len(words & {'the','and','your','you','with','this','for','from','in','of','a','to','is','as'}) < 6:
        raise ValueError('Description needs natural English prose')


_TITLE_FORMS = {
    'globalmusic': [
        'A Little More in Love ☕ {topic}',
        'For Two, With Love — {topic}',
        'When the Cafe Feels Like a Date | {topic}',
        'Soft Kisses & Acoustic Strings — {topic}',
        'Stay a Little Longer 💗 {topic}',
        'A Sweet Evening Together | {topic}',
        'Love Sounds Better Here — {topic}',
        'Your Table for Two: {topic}',
        'The Kind of Love That Feels Like Home | {topic}',
        'Just Us and These Songs — {topic}',
        'A Warm Cup, a Soft Song, and You | {topic}',
        'Little Moments, Big Feelings — {topic}',
    ],
    'kpop': [
        'Korean Acoustic Pop for a Quiet Night | {topic}',
        'A Softer Side of K-Pop — {topic}',
        'Unplugged Hearts: {topic}',
        'Korean Love Songs After Sunset | {topic}',
    ],
    'healing': [
        'Rain on the Leaves | {topic}', 'A Forest Pause — {topic}',
        'Let the River Slow the Day | {topic}', 'Quiet Nature, Clear Mind: {topic}',
    ],
    'starbucks': [
        'The Cafe Is Open ☕ {topic}', 'A Window Seat and Warm Coffee | {topic}',
        'Easy Instrumentals for Slow Mornings — {topic}', 'Coffee, Light, and a Little Calm | {topic}',
    ],
    'mbb': [
        'An Unhurried Hour with the Classics | {topic}', 'Piano, Strings, and Stillness — {topic}',
        'A Quiet Room for Classical Music | {topic}', 'Timeless Pieces for a Gentle Evening — {topic}',
    ],
}


def _unique_title(channel, topic):
    """Create varied, topic-led titles instead of appending the same generic suffix."""
    topic = ' '.join(topic.split()).strip(' |')
    forms = _TITLE_FORMS.get(channel, ['{topic} | A Playlist for the Moment'])
    candidates = [form.format(topic=topic) for form in forms]
    random.shuffle(candidates)
    for title in candidates:
        if len(title) <= 100:
            return title
    # Keep the human-written hook intact and trim only the topic tail if needed.
    form = random.choice(forms)
    room = 100 - len(form.format(topic=''))
    short_topic = topic[:max(1, room)].rsplit(' ', 1)[0]
    return form.format(topic=short_topic).strip(' |—-')[:100]


def _fit_description_length(text: str, min_len: int = 850, max_len: int = 1150) -> str:
    """Guarantee English description is strictly between 800 and 1200 characters."""
    text = text.strip()
    if len(text) > max_len:
        parts = text.split("\n\n")
        while len("\n\n".join(parts)) > max_len and len(parts) > 2:
            mid = parts[1]
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', mid) if s.strip()]
            if len(sentences) > 1:
                parts[1] = " ".join(sentences[:-1])
            else:
                break
        text = "\n\n".join(parts).strip()
        if len(text) > max_len:
            clipped = text[:max_len]
            last_punct = max(clipped.rfind("."), clipped.rfind("!"), clipped.rfind("?"))
            if last_punct >= min_len:
                text = clipped[:last_punct + 1].strip()
    elif len(text) < min_len:
        padding = (
            "Save this playlist to your personal library so you can return to it whenever you need "
            "a peaceful, comforting atmosphere. Share this music with friends or family who enjoy "
            "unhurried acoustic sessions and relaxing ambient moments."
        )
        text = text + "\n\n" + padding
    return text


def playlist_metadata(channel, topic, minutes):
    labels = {'healing': 'Nature Sounds', 'kpop': 'Korean Acoustic Pop',
              'globalmusic': 'Sweet Romantic Songs', 'mbb': 'Classical Music',
              'starbucks': 'Instrumental Cafe Music'}
    angles = {
        'healing': 'Let the sounds of nature become a gentle backdrop to your day. Listen for the small changes in the rain, leaves, and water, and choose a comfortable volume for the space around you.',
        'kpop': 'Make room for Korean pop with an acoustic, unplugged spirit. Listen for the connection between the vocals and the accompaniment, and enjoy the different moods a song can bring to a quiet evening or a familiar daily routine.',
        'globalmusic': 'This playlist is for the lovely little moments shared by two people: lingering over coffee, walking home together, or smiling at a message from someone special. Gentle romantic vocals and acoustic textures keep the mood sweet without making it overly dramatic. Let the songs play while you cook, talk, read, or enjoy a slow evening together.',
        'mbb': 'Spend some time with classical music and the details that reward an unhurried listen. Follow the melodies, notice the changes in expression, and let the music accompany reading, a quiet afternoon, or a comfortable moment away from a busy day.',
        'starbucks': 'Bring a relaxed cafe mood to your desk with instrumental music. Keep it nearby while you read, write, organize your day, or take a coffee break. With no lyrics to follow, you can choose how closely to listen and how softly the music sits in your space.',
    }
    topic = ' '.join(topic.split()).strip(' |')
    if re.search(r'[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]', topic):
        raise ValueError('Playlist topic must be translated into English')
    title = _unique_title(channel, topic)
    raw_description = (
        f'{topic}. {angles[channel]}\n\n'
        f'Enjoy this approximately {round(minutes)}-minute playlist while sharing coffee, preparing dinner, reading, or unwinding at home. The carefully arranged music brings together the channel\'s signature sound and a relaxed flow for a warm, unhurried atmosphere. Let the music play in the background or listen closely to the details and changing moods.\n\n'
        'Use this session as a gentle soundtrack for a break, a quiet conversation, or a slower part of your day. Keep the volume comfortable and return whenever the mood suits you.\n\n'
        'Which scene or feeling should inspire a future playlist? Tell us in the comments. Subscribe for more original listening sessions, fresh themes, and carefully selected music. Thank you for spending part of your day with us.'
    )
    description = _fit_description_length(raw_description, 850, 1150)
    validate_metadata(title, description)
    return title, description, [labels[channel], topic], False
