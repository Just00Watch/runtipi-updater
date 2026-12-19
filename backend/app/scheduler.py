from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from . import db, updater, logger

sched = BackgroundScheduler(daemon=True)


def _job():
    updater.run_check(trigger="schedule")


def configure():
    """Ayarlandirmaya gore job-u (cron ve ya her N saat) qurur."""
    if not sched.running:
        return
    s = db.get_settings()
    try:
        sched.remove_job("check")
    except Exception:
        pass
    cron = (s.get("check_schedule_cron") or "").strip()
    try:
        if cron:
            trigger = CronTrigger.from_crontab(cron)
            desc = f"cron: {cron}"
        else:
            hours = max(1, int(s.get("check_interval_hours") or 12))
            trigger = IntervalTrigger(hours=hours)
            desc = f"her {hours} saatda bir"
        sched.add_job(_job, trigger, id="check", max_instances=1,
                      coalesce=True, misfire_grace_time=600)
        logger.info(f"Yoxlama planlashdirildi ({desc})")
    except ValueError as e:
        logger.warning(f"Plashdirma sehvdir, defolt 12 saat tetbiq edildi: {e}")
        sched.add_job(_job, IntervalTrigger(hours=12), id="check",
                      max_instances=1, coalesce=True, misfire_grace_time=600)


def start():
    sched.start()
    configure()


def next_run():
    job = sched.get_job("check")
    if job and job.next_run_time:
        return job.next_run_time.strftime("%Y-%m-%d %H:%M:%S")
    return None
