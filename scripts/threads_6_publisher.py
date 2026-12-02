"""Threads entry point using the shared identity-checked image-card publisher."""
import os
import meta_12_publisher as publisher

if __name__ == '__main__':
    if os.environ.get('THREADS_6_LIVE', 'true').lower() != 'false':
        os.environ['META_PUBLISH_PLATFORM'] = 'threads'
        os.environ['META_LIVE_PUBLISH'] = 'true'
        publisher.main()
