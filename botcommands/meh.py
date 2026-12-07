import feedparser
import random
from html.parser import HTMLParser
from pathlib import Path
from botcommands.natural_chat import get_chat_with_image
import aiohttp
import asyncio

# from dotenv import load_dotenv

storage = Path('./storage')
print(storage.absolute())


# def download_img(pic_url):
#     # with storage.open('wb') as handle:
#     with open(f"{storage.absolute()}/meh.png", 'wb') as handle:
#             response = requests.get(pic_url, stream=True)
#
#             if not response.ok:
#                 pass
#
#             for block in response.iter_content(1024):
#                 if not block:
#                     break
#
#                 handle.write(block)
#     return "meh.png"


async def download_img(pic_url, file_name='meh.png'):
    async with aiohttp.ClientSession() as session:
        async with session.get(pic_url) as response:
            if response.status != 200:
                return None

            file_path = f"{storage.absolute()}/{file_name}"

            with open(file_path, 'wb') as file:
                while True:
                    chunk = await response.content.read(1024)
                    if not chunk:
                        break
                    file.write(chunk)

            return file_path


async def get_observation():
    try:
        return await get_chat_with_image(f"{storage.absolute()}/meh.png", "This is a daily deal can you tell us about the product and weather or not it is worth purchasing? If it is underwelming then use the word 'meh' excessively.")
    except Exception as e:
        print(e)
        observations = [
            "Now I'm doing the shopping. . . ",
            "Where did it all go wrong?",
            "Meh.",
            "I'd snatch that up.",
            "Nobody is going to buy this."
        ]
        return random.choice(observations)


class DealImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.image_url = None

    def handle_starttag(self, tag, attrs):
        if tag == 'img' and self.image_url is None:
            self.image_url = dict(attrs).get('src') or None


async def get_meh(observation=True):
    feed = await asyncio.to_thread(feedparser.parse, 'https://meh.com/deals.rss')
    deal = feed.entries[0]
    parser = DealImageParser()
    parser.feed(deal.get('summary', ''))
    parser.close()
    if not parser.image_url:
        raise ValueError('The latest Meh deal has no image in the RSS feed')
    if not await download_img(parser.image_url):
        raise RuntimeError('Could not download the latest Meh deal image')

    msg = await get_observation() if observation else ""
    return f"{msg}\n```{deal.title}```\n{deal.link}\n"


if __name__ == '__main__':
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(get_meh(observation=True))

    print(result)
