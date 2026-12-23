import subprocess
import sys
import unittest
from demo.stage4lite import q2, session


@unittest.skipUnless(sys.platform == "win32", "Windows permission rules")
class ParentOnly(unittest.TestCase):
    def test_in_memory_rules(self):
        for script in (session.ACL, q2.ACL):
            self.assertIn(session.ACL_RULES, script)
        script = session.ACL_RULES + r"""
$ErrorActionPreference='Stop'
function New-SyntheticRule($id, $mask, $inherit) {
    [pscustomobject]@{IdentityReference=[pscustomobject]@{Value=$id}; AccessControlType='Allow';
        FileSystemRights=$mask; IsInherited=$false; InheritanceFlags=$inherit; PropagationFlags='None'}
}
$userRule=New-SyntheticRule 'owner' 2032127 3
$fileRule=New-SyntheticRule 'owner' 2032127 0
$extra=New-SyntheticRule 'group' 1179817 3
if (!(Test-PrivateRules @($userRule) owner group $true $true $true)) {exit 1}
if (!(Test-PrivateRules @($fileRule) owner group $false $false $false)) {exit 2}
foreach ($inherit in @(3,0)) {
    $extra.InheritanceFlags=$inherit
    if (!(Test-PrivateRules @($extra,$userRule) owner group $true $true $true)) {exit 3}
    if (Test-PrivateRules @($extra,$userRule) owner group $false $true $true) {exit 4}
    if (Test-PrivateRules @($extra,$fileRule) owner group $false $false $false) {exit 5}
}
foreach ($mask in @(2032127,1245631,1179819,1245353,1179816,0)) {
    $extra.FileSystemRights=$mask
    if (Test-PrivateRules @($extra,$userRule) owner group $true $true $true) {exit 6}
}
$extra.FileSystemRights=1179817
if (Test-PrivateRules @($extra,$userRule,$extra) owner group $true $true $true) {exit 7}
if (Test-PrivateRules @($extra,$userRule) owner other $true $true $true) {exit 8}
if (Test-PrivateRules @($userRule) owner group $false $true $false) {exit 9}
$extra.IsInherited=$true
if (Test-PrivateRules @($extra,$userRule) owner group $true $true $true) {exit 10}
$extra.IsInherited=$false
$extra.AccessControlType='Deny'
if (Test-PrivateRules @($extra,$userRule) owner group $true $true $true) {exit 11}
"""
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                       check=True, timeout=15, capture_output=True)
