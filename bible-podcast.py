#!/usr/bin/env python
"""Build the Bible in a Year podcast feed and its audio files.

Run once with no arguments, or with --loop to rebuild shortly after
midnight every day.
"""

import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import requests
from feedgen.feed import FeedGenerator

BASE_URL = os.environ.get('BASE_URL', 'https://bible-podcast.greghare.me').rstrip('/')
OUTPUT_DIR = os.environ.get('OUTPUT_DIR', 'public')
MEDIA_DIR = os.path.join(OUTPUT_DIR, 'media')
FEED_PATH = os.path.join(OUTPUT_DIR, 'feed.rss')
PLAN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reading_plan.json')
API_URL = os.environ.get('ESV_API_URL', 'https://api.esv.org/v3/passage/audio/')
TIMEZONE = ZoneInfo(os.environ.get('PODCAST_TIMEZONE', 'America/New_York'))

# The ESV API terms do not allow storing more than 500 consecutive verses
MAX_VERSES = 500


def select_readings(plan, today):
    """Return (date, reading) pairs, newest first, up to MAX_VERSES verses.

    Days the plan does not cover (such as December 29-31) add nothing new.
    Early in January the list carries back into the previous December.
    """
    keys = list(plan)
    # Parse against a leap year so that any month and day is valid
    parsed = [datetime.strptime(key + ' 2000', '%B %d %Y') for key in keys]
    month_days = [(d.month, d.day) for d in parsed]
    year = today.year
    index = sum(1 for md in month_days if md <= (today.month, today.day)) - 1
    if index < 0:
        index, year = len(keys) - 1, year - 1

    selected, verses = [], 0
    while len(selected) < len(keys):
        entry = plan[keys[index]]
        verses += entry['verse_count']
        if selected and verses > MAX_VERSES:
            break
        selected.append((date(year, *month_days[index]), entry['reading']))
        index -= 1
        if index < 0:
            index, year = len(keys) - 1, year - 1
    return selected


def download_passage(passage, filepath, api_key):
    response = requests.get(API_URL, params={'q': passage},
                            headers={'Authorization': 'Token %s' % api_key},
                            timeout=120)
    response.raise_for_status()
    content_type = response.headers.get('Content-Type', '')
    if not content_type.startswith('audio/'):
        raise RuntimeError('Expected audio for "%s", got "%s"' % (passage, content_type))

    with open(filepath + '.part', 'wb') as out_file:
        out_file.write(response.content)
    os.replace(filepath + '.part', filepath)
    print('Added "%s" successfully' % filepath)


def new_feed():
    pc = FeedGenerator()
    pc.load_extension('podcast')

    pc.podcast.itunes_category('Education')
    pc.podcast.itunes_owner('Greg Hare', 'greg@greghare.me')
    pc.podcast.itunes_image('https://pngimg.com/uploads/bible/bible_PNG22.png')

    pc.title('Bible in a Year')
    pc.author({'name': 'Greg Hare'})
    pc.link(href='https://greghare.me', rel='alternate')
    pc.subtitle('A podcast feed updated daily with a new reading from the ESV Bible')
    pc.link(href=BASE_URL + '/feed.rss', rel='self')
    pc.language('en')
    return pc


def build():
    api_key = os.environ.get('ESV_API_KEY', '').strip()
    if not api_key:
        raise RuntimeError('ESV_API_KEY is not set')

    with open(PLAN_PATH) as data_file:
        plan = json.load(data_file)
    readings = select_readings(plan, datetime.now(TIMEZONE).date())

    os.makedirs(MEDIA_DIR, exist_ok=True)

    # Remove old audio first so we never hold more than the verse limit
    wanted = {reading + '.mp3' for _, reading in readings}
    for name in os.listdir(MEDIA_DIR):
        if name.endswith(('.mp3', '.part')) and name not in wanted:
            os.remove(os.path.join(MEDIA_DIR, name))

    pc = new_feed()
    for day, reading in readings:
        filename = reading + '.mp3'
        filepath = os.path.join(MEDIA_DIR, filename)
        if not os.path.exists(filepath):
            download_passage(reading, filepath, api_key)

        pe = pc.add_entry(order='append')
        pe.id('media/' + filename)
        pe.title(reading)
        pe.description('Listen to ' + reading)
        pe.enclosure(BASE_URL + '/media/' + quote(filename),
                     str(os.path.getsize(filepath)), 'audio/mpeg')
        pe.pubDate(datetime(day.year, day.month, day.day, tzinfo=TIMEZONE))

    pc.rss_file(FEED_PATH + '.part')
    os.replace(FEED_PATH + '.part', FEED_PATH)
    print('Feed written with %d episodes' % len(readings))


def seconds_until_tomorrow():
    now = datetime.now(TIMEZONE)
    tomorrow = datetime.combine(now.date() + timedelta(days=1),
                                datetime.min.time(), TIMEZONE)
    return tomorrow.timestamp() - now.timestamp() + 300


def loop():
    while True:
        try:
            build()
            delay = seconds_until_tomorrow()
        except Exception as error:
            print('Build failed, retrying in an hour: %s' % error)
            delay = 3600
        time.sleep(delay)


if __name__ == '__main__':
    if '--loop' in sys.argv:
        loop()
    else:
        build()
