#chess_clients.py

import asyncio

async def tcp_client(IP, port):
    reader, writer = await asyncio.open_connection(IP, port)

    async def listen():
        while True:
            data = await reader.read(100000)
            if not data:
                break
            print("received:", data.decode().strip())

    # Chạy listener song song
    asyncio.create_task(listen())

    while True:
        msg = input("sent: ")
        writer.write(msg.encode())
        await writer.drain()

asyncio.run(tcp_client())
