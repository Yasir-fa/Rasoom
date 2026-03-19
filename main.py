# =============================================================================
# main.py
# نقطة الدخول الرئيسية لبرنامج رسوم
# =============================================================================

import sys
import os
import logging
import traceback

# إضافة المجلد الجذر لمسار Python
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QFontDatabase, QIcon


# =============================================================================
# إعداد سجل الأخطاء
# =============================================================================

def setup_logging():
    logs_dir = os.path.join(BASE_DIR, 'logs')
    os.makedirs(logs_dir, exist_ok=True)
    log_file = os.path.join(logs_dir, 'error_log.txt')

    logging.basicConfig(
        filename=log_file,
        level=logging.ERROR,
        format='%(asctime)s | %(levelname)s | %(message)s',
        encoding='utf-8'
    )

    # أيضاً اطبع للكونسول أثناء التطوير
    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG)
    console.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s'))
    logging.getLogger().addHandler(console)
    logging.getLogger().setLevel(logging.DEBUG)


def handle_exception(exc_type, exc_value, exc_tb):
    """معالجة الأخطاء غير المتوقعة"""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return

    error_msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))
    logging.error(f"خطأ غير متوقع:\n{error_msg}")

    try:
        QMessageBox.critical(
            None,
            "خطأ غير متوقع",
            f"حدث خطأ غير متوقع.\nتم حفظ التفاصيل في ملف error_log.txt\n\n{str(exc_value)}",
            QMessageBox.Ok
        )
    except Exception:
        pass


sys.excepthook = handle_exception


# =============================================================================
# تطبيق PyQt5
# =============================================================================

class RasoomApp:
    """تطبيق رسوم الرئيسي"""

    def __init__(self):
        self.app            = None
        self.login_window   = None
        self.main_window    = None
        self.setup_wizard   = None
        self.auth_service   = None

    def run(self):
        setup_logging()

        # ── تفعيل تكيف الدقة العالية (High DPI) ──────────────────────
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

        # ── إنشاء التطبيق ─────────────────────────────────────────────
        self.app = QApplication(sys.argv)
        self.app.setLayoutDirection(Qt.RightToLeft)
        self.app.setApplicationName("رسوم")
        self.app.setApplicationVersion("1.0.0")
        self.app.setOrganizationName("جامعة الكوت")

        # ── تحميل الخطوط ──────────────────────────────────────────────
        self._load_fonts()

        # ── تحميل الثيم ───────────────────────────────────────────────
        self._load_stylesheet()

        # ── تهيئة قاعدة البيانات ──────────────────────────────────────
        from core.database import db_manager
        db_manager.initialize()

        # ── تهيئة التشفير ─────────────────────────────────────────────
        from core.encryption import encryption_manager
        encryption_manager.initialize('rasoom_uk_2024_master_enc_key_v1')

        # ── خدمة المصادقة ──────────────────────────────────────────────
        from core.auth import AuthService
        self.auth_service = AuthService(db_manager)

        # ── أول تشغيل أو تسجيل دخول ──────────────────────────────────
        if db_manager.is_first_run():
            self._show_setup_wizard(db_manager)
        else:
            self._show_login(db_manager)

        return self.app.exec_()

    # ------------------------------------------------------------------
    # تحميل الخطوط
    # ------------------------------------------------------------------

    def _load_fonts(self):
        fonts_dir = os.path.join(BASE_DIR, 'assets', 'fonts')
        if not os.path.exists(fonts_dir):
            return

        loaded = 0
        for fname in os.listdir(fonts_dir):
            if fname.lower().endswith(('.ttf', '.otf')):
                font_path = os.path.join(fonts_dir, fname)
                fid = QFontDatabase.addApplicationFont(font_path)
                if fid >= 0:
                    loaded += 1

        # تعيين الخط الافتراضي
        try:
            # PyQt5 >= 5.15
            available_families = QFontDatabase.families()
        except Exception:
            try:
                # PyQt5 < 5.15
                available_families = QFontDatabase().families()
            except Exception:
                available_families = []

        for preferred in ["Cairo", "Tajawal", "Traditional Arabic", "Arial"]:
            if preferred in available_families or preferred == "Arial":
                self.app.setFont(QFont(preferred, 11))
                logging.debug(f"الخط المستخدم: {preferred}")
                break

    # ------------------------------------------------------------------
    # تحميل الثيم
    # ------------------------------------------------------------------

    def _load_stylesheet(self):
        qss_path = os.path.join(BASE_DIR, 'assets', 'styles', 'main.qss')
        if os.path.exists(qss_path):
            try:
                with open(qss_path, 'r', encoding='utf-8') as f:
                    self.app.setStyleSheet(f.read())
            except Exception as e:
                logging.error(f"خطأ تحميل الثيم: {e}")

    # ------------------------------------------------------------------
    # معالج الإعداد الأول
    # ------------------------------------------------------------------

    def _show_setup_wizard(self, db_manager):
        from views.setup_wizard import SetupWizard
        self.setup_wizard = SetupWizard(db_manager)
        self.setup_wizard.setup_complete.connect(self._on_setup_complete)
        self.setup_wizard.show()

    def _on_setup_complete(self):
        if self.setup_wizard:
            self.setup_wizard.close()
        self._show_login(None)

    # ------------------------------------------------------------------
    # شاشة تسجيل الدخول
    # ------------------------------------------------------------------

    def _show_login(self, db_manager_arg):
        from core.database import db_manager as db
        from views.login import LoginWindow
        self.login_window = LoginWindow(db, self.auth_service)
        self.login_window.login_successful.connect(self._on_login_success)
        self.login_window.show()

    def _on_login_success(self, user: dict):
        if self.login_window:
            self.login_window.hide()
        # تشغيل فحص التنبيهات في الخلفية
        try:
            from core.notifications import notification_manager
            from core.backup import BackupManager, backup_manager as bm_ref
            import core.backup as backup_module
            from core.database import db_manager as _db
            backup_module.backup_manager = BackupManager(_db)
            notification_manager.check_and_generate()
        except Exception:
            pass
        self._show_main_window()

    # ------------------------------------------------------------------
    # النافذة الرئيسية
    # ------------------------------------------------------------------

    def _show_main_window(self):
        from views.main_window import MainWindow
        self.main_window = MainWindow(self.auth_service)
        self.main_window.logout_requested.connect(self._on_logout)
        self.main_window.show()

        if self.login_window:
            self.login_window.close()

    def _on_logout(self):
        if self.main_window:
            self.main_window.close()
            self.main_window = None
        self._show_login(None)


# =============================================================================
# نقطة الدخول
# =============================================================================

if __name__ == '__main__':
    rasoom = RasoomApp()
    sys.exit(rasoom.run())
