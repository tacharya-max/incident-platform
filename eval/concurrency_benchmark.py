import asyncio
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter

from core.fingerprints import generate_fingerprint


async def receive_log():
    # Simulate waiting for logs over a network
    await asyncio.sleep(0.05)


async def receive_logs_async(count):
    await asyncio.gather(*(receive_log() for _ in range(count)))


async def receive_logs_sequential(count):
    for _ in range(count):
        await receive_log()


def process_log(index):
    return generate_fingerprint(
        "payments",
        "development",
        "log",
        f"Payment failed for user {index}",
    )


def main():
    count = 100

    start = perf_counter()
    asyncio.run(receive_logs_sequential(count))
    sequential_io_time = perf_counter() - start

    start = perf_counter()
    asyncio.run(receive_logs_async(count))
    async_io_time = perf_counter() - start

    print("I/O workload:", count, "logs")
    print(f"Sequential: {sequential_io_time:.4f}s")
    print(f"Asyncio: {async_io_time:.4f}s")

    count = 100_000

    start = perf_counter()
    sequential_results = [process_log(index) for index in range(count)]
    sequential_cpu_time = perf_counter() - start

    start = perf_counter()

    with ProcessPoolExecutor(max_workers=4) as executor:
        parallel_results = list(
            executor.map(
                process_log,
                range(count),
                chunksize=1000,
            )
        )

    multiprocessing_time = perf_counter() - start

    assert sequential_results == parallel_results

    print("\nCPU workload:", count, "logs")
    print(f"Sequential: {sequential_cpu_time:.4f}s")
    print(f"Multiprocessing: {multiprocessing_time:.4f}s")
    print("Results match:", True)


if __name__ == "__main__":
    main()
