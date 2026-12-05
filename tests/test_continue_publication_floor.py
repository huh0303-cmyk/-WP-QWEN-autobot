from datetime import datetime
from scripts.continue_publication_floor import backlog,KST
NOW=datetime(2026,12,5,11,30,tzinfo=KST)


def report(status='DUE',slot='11:29',dispatched=2,day='2026-12-05'):
    return {'platform':'blogger','day_kst':day,'dispatched':dispatched,'sites':[{'status':status,'slot_kst':slot}]}


def test_successful_bounded_batch_can_continue_current_due_backlog():
    assert backlog([report()],NOW)=={'blogger'}


def test_future_and_previous_day_are_not_advanced():
    assert not backlog([report(slot='12:00'),report(day='2026-12-04')],NOW)


def test_blocked_or_unadvanced_batches_never_loop():
    for state in ('PUBLISHED','RUNNING','READ_ERROR','REPAIR_REQUIRED','DISPATCH_UNCERTAIN'):
        assert not backlog([report(status=state)],NOW)
    assert not backlog([report(dispatched=0)],NOW)


def test_invalid_slots_do_not_dispatch():
    for slot in ('bad','25:00','11:70'):
        assert not backlog([report(slot=slot)],NOW)
