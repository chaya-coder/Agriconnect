import asyncio, edge_tts
async def main():
    for v in ["en-IN-NeerjaNeural","en-US-AndrewNeural","en-IN-PrabhatNeural"]:
        await edge_tts.Communicate("AgriConnect AI helps farmers trade directly and fairly, with live bidding and honest numbers.", v).save(f"video/out/audio/test_{v}.mp3")
        print("ok", v)
asyncio.run(main())
