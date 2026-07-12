import os
import discord
from discord.ext import tasks, commands
import praw
from dotenv import load_dotenv

# Load credentials
load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID"))
SUBREDDIT_NAME = os.getenv("REDDIT_SUBREDDIT")
INTERVAL = int(os.getenv("FETCH_INTERVAL_SECONDS", 600))

# Initialize Reddit API client
reddit = praw.Reddit(
    client_id=os.getenv("REDDIT_CLIENT_ID"),
    client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
    user_agent="discord:reddit_auto_poster:v1.0 (by /u/Eternal)"
)

class RedditBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)
        self.seen_posts = set()  # Keeps track of sent posts during runtime

    async def on_ready(self):
        print(f"Logged in successfully as {self.user.name}")
        # Start the background loop when the bot boots up
        self.check_reddit.start()

    @tasks.loop(seconds=INTERVAL)
    async def check_reddit(self):
        channel = self.get_channel(CHANNEL_ID)
        if not channel:
            print("Error: Target Discord channel not found.")
            return

        try:
            subreddit = reddit.subreddit(SUBREDDIT_NAME)
            # Fetch the top 5 newest submissions
            for submission in subreddit.new(limit=5):
                if submission.id not in self.seen_posts:
                    self.seen_posts.add(submission.id)
                    
                    # Create a clean embed card for the Discord message
                    embed = discord.Embed(
                        title=submission.title[:256],
                        url=f"https://reddit.com{submission.permalink}",
                        description=submission.selftext[:500] if submission.selftext else "Link/Image Post",
                        color=0xFF4500 # Reddit Orange
                    )
                    embed.set_author(name=f"r/{SUBREDDIT_NAME} • u/{submission.author}")
                    
                    # Handle media preview if available
                    if hasattr(submission, 'url') and any(submission.url.endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif']):
                        embed.set_image(url=submission.url)
                        
                    await channel.send(embed=embed)
                    print(f"Dispatched post: {submission.title}")
                    
        except Exception as e:
            print(f"An error occurred while fetching Reddit data: {e}")

bot = RedditBot()
bot.run(TOKEN)