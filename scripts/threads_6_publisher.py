"""Legacy Threads entry point. Disabled by default: Meta 12 owns Threads slots.

Set THREADS_6_LIVE=true explicitly to run it (manual reactivation test only).
"""
import os

if __name__ == '__main__':
    if os.environ.get('THREADS_6_LIVE', 'false').lower() == 'true':
        import meta_12_publisher as publisher
        os.environ['META_PUBLISH_PLATFORM'] = 'threads'
        os.environ['META_LIVE_PUBLISH'] = 'true'
        publisher.main()
    else:
        print('RESULT=SKIPPED THREADS_6_DISABLED Meta 12 publisher owns Threads slots; '
              'set THREADS_6_LIVE=true to run manually')
