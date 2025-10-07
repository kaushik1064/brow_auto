import gc
import psutil
import logging

logger = logging.getLogger('memory_manager')

def cleanup_memory():
    try:
        gc.collect()
        process = psutil.Process()
        memory_percent = process.memory_percent()
        if memory_percent > 85:
            logger.warning(f"High memory usage: {memory_percent:.1f}%")
            gc.collect()
    except Exception as e:
        logger.error(f"Memory cleanup failed: {e}")