import asyncio

# Danh sách các client đang kết nối
clients = set()

async def handle_client(reader, writer):
    addr = writer.get_extra_info("peername")  # Lấy địa chỉ IP + port
    print(f"connected from {addr}")
    clients.add(writer)

    try:
        while True:
            data = await reader.read(100000)
            if not data:
                break
            message = data.decode().strip()
            print(f"{addr} sent: {message}")

            for client in clients:
                if client != writer:
                    client.write(f"{addr} sent: {message}\n".encode())
                    await client.drain()
    except Exception as e:
        print("error:", e)
    finally:
        print(f"Client {addr} disconnected")
        clients.remove(writer)
        writer.close()
        await writer.wait_closed()

async def main(port):
    server = await asyncio.start_server(handle_client, "0.0.0.0", port)
    print("Server is running on {port}...")
    async with server:
        await server.serve_forever()

asyncio.run(main())
