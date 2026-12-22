"""Filter Windows toasts locally. Never store unrelated messages."""
import re
import ctypes as ct
from ctypes import wintypes as wt

def web_count():
    # Only a visible window title with the WhatsApp tab selected can supply a count.
    user=ct.WinDLL("user32")
    cb=ct.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    user.EnumWindows.argtypes=[cb,wt.LPARAM]
    user.GetWindowTextW.argtypes=[wt.HWND,wt.LPWSTR,ct.c_int]
    user.IsWindowVisible.argtypes=[wt.HWND]
    counts=[]
    @cb
    def visit(hwnd,_):
        if user.IsWindowVisible(hwnd):
            buf=ct.create_unicode_buffer(256)
            user.GetWindowTextW(hwnd,buf,len(buf))
            match=re.match(r"^\((\d+)\)\s*WhatsApp(?: Web)?(?:$|\s+[-–—])",buf.value,re.I)
            if match:counts.append(int(match[1]))
        return True
    user.EnumWindows(visit,0)
    return max(counts,default=None)

def read_notification(n,private=True,sender_only=False):
    from winrt.windows.applicationmodel import AppInfo
    from winrt.windows.ui.notifications import KnownNotificationBindings
    info=n.app_info
    try:app=info.display_info.display_name.casefold().strip()
    except Exception:app=""
    try:aid=info.app_user_model_id.casefold()
    except Exception:aid=""
    direct=app in ("whatsapp","whatsapp beta","whatsapp web","web.whatsapp.com") or "whatsappdesktop" in aid or "web.whatsapp.com" in aid
    browser=any(x in app+" "+aid for x in ("chrome","edge","firefox","brave","opera","vivaldi","chromium"))
    if not direct and not browser:return None
    texts=[]
    if not direct or not private or sender_only:
        binding=n.notification.visual.get_binding(KnownNotificationBindings.toast_generic)
        if binding:texts=[t.text.strip() for t in binding.get_text_elements() if t.text]
    def origin(t):
        return t.casefold().rstrip("/") in ("web.whatsapp.com","https://web.whatsapp.com")
    if not direct and not any(origin(t) for t in texts):return None
    clean=[t for t in texts if not origin(t)]
    if private:
        # Only the first notification field may identify a conversation.
        title=clean[0] if sender_only and clean else ""
        if title.casefold() in ("whatsapp","whatsapp web","nova mensagem","nova mensagem do whatsapp") or title=="":
            title=""
        clean=[title]
    return {"id":(n.id,str(n.creation_time)),"app":"WhatsApp Web" if browser else "WhatsApp",
            "title":clean[0] if clean else "","body":" ".join(clean[1:])}

def begin_permission():
    from winrt.windows.ui.notifications.management import UserNotificationListener
    return UserNotificationListener.current.request_access_async()

async def snapshot(request_permission=False,private=True,sender_only=False):
    from winrt.windows.applicationmodel import AppInfo
    from winrt.windows.ui.notifications.management import UserNotificationListener
    from winrt.windows.ui.notifications import NotificationKinds
    items=[];errors=0
    try:
        listener=UserNotificationListener.current
        status=(await listener.request_access_async() if request_permission else listener.get_access_status()).name
        if status=="ALLOWED":
            for n in await listener.get_notifications_async(NotificationKinds.TOAST):
                try:
                    item=read_notification(n,private,sender_only)
                    if item:items.append(item)
                except Exception:errors+=1
    except OSError:status="DENIED"
    return dict(access=status,items=items,private=private,sender_only=sender_only,web_count=web_count(),parse_errors=errors)
