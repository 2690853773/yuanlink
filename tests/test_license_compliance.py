import unittest

from shared.protocol.session import (
    LicenseDeclaration,
    ThirdPartyNotice,
    build_release_checklist,
)


class LicenseComplianceTests(unittest.TestCase):
    def test_project_declares_agpl_and_no_commercial_edition(self):
        declaration = LicenseDeclaration()

        self.assertEqual(declaration.project_license, "AGPL-3.0")
        self.assertFalse(declaration.has_commercial_edition)
        self.assertEqual(declaration.open_core, False)

    def test_qt_lgpl_dynamic_link_and_libwebrtc_bsd(self):
        notice = ThirdPartyNotice()

        self.assertEqual(notice.qt_license, "LGPLv3")
        self.assertTrue(notice.qt_dynamic_linking)
        self.assertEqual(notice.libwebrtc_license, "BSD")

    def test_release_checklist_includes_compliance_items(self):
        checklist = build_release_checklist()

        for expected in (
            "AGPL-3.0 LICENSE",
            "Qt LGPLv3",
            "libwebrtc BSD",
            "第三方组件合规清单",
        ):
            self.assertTrue(any(expected in item for item in checklist), expected)


if __name__ == "__main__":
    unittest.main()
