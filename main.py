import os
import sys
import json
import wx
import time
import subprocess as sp
import threading as th
import paramiko as pm
import shlex

app = wx.App()
mydir = os.path.dirname(os.path.abspath(__file__))
rulespath = os.path.join(mydir, "rules.json")
sshpath = os.path.join(mydir, "cue_config.json")
timestart = 0
started = False
running = False
if os.path.exists(rulespath):
    with open(rulespath, "r") as f:
        rules = json.loads(f.read())
else:
    rules = {
        "loop": 0,
        "startmode": 0,
        "cuemode": 0,
        "items": []
    }

if os.path.exists(sshpath):
    with open(sshpath, "r") as f:
        cueinfo = json.loads(f.read())
else:
    cueinfo = {
        "renderEload": "",
        "renderErun": "",
        "renderEldl": "",
        "sshIP": "127.0.0.1",
        "sshPORT": 2222,
        "sshUNAME": "i1root",
        "sshPASS": "root"
    }

lengths = [ #lengths in seconds of each loop
    5*60, #5mins
    10*60, #10mins
    15*60, #15mins
    20*60, #20mins
    30*60, #30mins
    60*60, #60mins
]
ldlflavors = [
    "None (Older)", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J"
]

def perform_item(item):
    ldls = [[], ["A"], ["B"], ["C"], ["D"], ["E"], ["F"], ["G"], ["H"], ["I"], ["J"]]
    ldls_emu = ["", " A", " B", " C", " D", " E", " F", " G", " H", " I", " J"]
    if rules["cuemode"]:
        with pm.SSHClient() as client:
            client.set_missing_host_key_policy(pm.AutoAddPolicy())
            client.connect(hostname=cueinfo["sshIP"], port=cueinfo["sshPORT"], username=cueinfo["sshUNAME"], password=cueinfo["sshPASS"], timeout=30)
        
            if item["type"] == 0: #load
                cmd = "runomni /twc/util/load.pyc local "+item["flavor"] + ((" "+item["tag"]) if item["tag"] else "")
            elif item["type"] == 1: #run
                cmd = "runomni /twc/util/run.pyc local"
            elif item["type"] == 2: #ldl on
                cmd = "runomni /twc/util/toggleNationalLDL.pyc 1" + ldls_emu[item["flavor"]]
            elif item["type"] == 3: #ldl off
                cmd = "runomni /twc/util/toggleNationalLDL.pyc 0" + ldls_emu[item["flavor"]]
            
            client.exec_command("su -l dgadmin -c "+shlex.quote(cmd))
    else:
        if item["type"] == 0: #load
            sp.run([sys.executable, cueinfo["renderEload"], "local", item["flavor"]] + ([item["tag"]] if item["tag"] else []))
        elif item["type"] == 1: #run
            sp.run([sys.executable, cueinfo["renderErun"], "local"])
        elif item["type"] == 2: #ldl on
            sp.run([sys.executable, cueinfo["renderEldl"], "1"] + ldls[item["flavor"]])
        elif item["type"] == 3: #ldl off
            sp.run([sys.executable, cueinfo["renderEldl"], "0"] + ldls[item["flavor"]])

def timer_thread():
    while True:
        if not running:
            break
        if started:
            secs = (int(time.time())-int(timestart)) % lengths[rules["loop"]]
            for item in rules["items"]:
                if item["time"] == secs:
                    th.Thread(target=perform_item, args=(item,)).start()
        time.sleep(1)

th.Thread(target=timer_thread).start()

class CueConfigMenu(wx.Dialog):
    def __init__(self, parent, title):
        super().__init__(parent, title=title, style=wx.CAPTION)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        sizer.Add(wx.StaticText(self, label="RenderE Load File"), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP | wx.LEFT | wx.RIGHT, 15)
        self.re_load = wx.FilePickerCtrl(self, path=cueinfo["renderEload"])
        sizer.Add(self.re_load, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, 4)

        sizer.Add(wx.StaticText(self, label="RenderE Run File"), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP | wx.LEFT | wx.RIGHT, 15)
        self.re_run = wx.FilePickerCtrl(self, path=cueinfo["renderErun"])
        sizer.Add(self.re_run, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, 4)

        sizer.Add(wx.StaticText(self, label="RenderE toggleNationalLdl"), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP | wx.LEFT | wx.RIGHT, 15)
        self.re_ldl = wx.FilePickerCtrl(self, path=cueinfo["renderEldl"])
        sizer.Add(self.re_ldl, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, 4)

        sizer.Add(wx.StaticText(self, label="SSH IP Address"), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP | wx.LEFT | wx.RIGHT, 15)
        self.ssh_ip = wx.TextCtrl(self, value=cueinfo["sshIP"])
        sizer.Add(self.ssh_ip, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, 4)
        
        sizer.Add(wx.StaticText(self, label="SSH Port"), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP, 4)
        self.ssh_port = wx.SpinCtrl(self, value=str(cueinfo["sshPORT"]), min=0, max=65535)
        sizer.Add(self.ssh_port, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, 4)
        
        sizer.Add(wx.StaticText(self, label="SSH Root Username"), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP, 4)
        self.ssh_uname = wx.TextCtrl(self, value=str(cueinfo["sshUNAME"]))
        sizer.Add(self.ssh_uname, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, 4)

        sizer.Add(wx.StaticText(self, label="SSH Root Password"), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP, 4)
        self.ssh_pass = wx.TextCtrl(self, value=str(cueinfo["sshPASS"]))
        sizer.Add(self.ssh_pass, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, 4)

        self.SetSizer(sizer)
        
        btnsz = self.CreateButtonSizer(wx.OK | wx.CANCEL)
        sizer.Add(btnsz, 0, wx.ALIGN_CENTER_HORIZONTAL | wx.BOTTOM, 15)
        
        sizer.Fit(self)
    
    def getcueconfig(self):
        return {
            "renderEload": self.re_load.GetPath(),
            "renderErun": self.re_run.GetPath(),
            "renderEldl": self.re_ldl.GetPath(),
            "sshIP": self.ssh_ip.GetValue(),
            "sshPORT": self.ssh_port.GetValue(),
            "sshUNAME": self.ssh_uname.GetValue(),
            "sshPASS": self.ssh_pass.GetValue()
        }

class CuerFrame(wx.Frame):
    def __init__(self, *args, **kwargs):
        super(CuerFrame, self).__init__(*args, **kwargs)
        
        actions = ["Load LF", "Run LF", "Nat LDL On", "Nat LDL Off"]
        
        topsizer = wx.BoxSizer(wx.VERTICAL)
        upper = wx.Panel(self)
        uppersizer = wx.BoxSizer(wx.HORIZONTAL)
        itemlist = wx.ListCtrl(upper, style=wx.LC_HRULES|wx.LC_VRULES|wx.LC_SINGLE_SEL|wx.LC_REPORT)
        for col, sz in [("Event", 300), ("Flavor", 100), ("Tag", 50), ("Time", 100)]:
            itemlist.AppendColumn(col, wx.LIST_FORMAT_CENTER, sz)
        for ival in rules["items"]:
            itemlist.Append([actions[ival["type"]], (ival["flavor"] if isinstance(ival["flavor"], str) else ldlflavors[ival["flavor"]]) if "flavor" in ival else "", ival.get("tag", ""), str(ival["time"]//60)+":"+str(ival["time"]%60).rjust(2, "0")])
        addinfo = wx.Panel(upper)
        addsizer = wx.BoxSizer(wx.VERTICAL)
        addsizer.Add(wx.StaticText(addinfo, label="Add Item"), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.ALL, 5)
        addtype = wx.Choice(addinfo, choices=actions)
        addLR = wx.Panel(addinfo)
        addLRsizer = wx.BoxSizer(wx.VERTICAL)
        flavorlabel = wx.StaticText(addLR, label="Flavor")
        addLRsizer.Add(flavorlabel, 0, wx.ALIGN_CENTER_HORIZONTAL, 0)
        
        flavorsel = wx.TextCtrl(addLR, value="D")
        flavorsel.SetHint("D, K, V, etc.")
        addLRsizer.Add(flavorsel, 0, wx.EXPAND | wx.ALL, 10)
        
        tagidlabel = wx.StaticText(addLR, label="Tag ID")
        addLRsizer.Add(tagidlabel, 0, wx.ALIGN_CENTER_HORIZONTAL, 0)
        tagid = wx.TextCtrl(addLR)
        tagid.SetHint("Leave Blank for None")
        addLRsizer.Add(tagid, 0, wx.EXPAND | wx.ALL, 10)
        
        flavorselLDL = wx.Choice(addLR, choices=["None (Older)", "A (Azul Large)", "B (Azul Small)", "C (WATT Normal)", "D (WATT Severe)", "E (WATT Hurricane)", "F (WATT Tornado)", "G (WATT Winter)", "H (WATT Storm)", "I (WATT Longform)", "J"])
        addLRsizer.Add(flavorselLDL, 0, wx.EXPAND | wx.ALL, 10)
        flavorselLDL.Hide()
        
        def changechoice(event):
            sel = addtype.GetSelection()
            if sel == 0:
                flavorlabel.Show()
                flavorsel.Show()
                flavorselLDL.Hide()
                tagid.Show()
                tagidlabel.Show()
            elif sel == 1:
                flavorlabel.Hide()
                flavorsel.Hide()
                flavorselLDL.Hide()
                tagid.Hide()
                tagidlabel.Hide()
            else:
                flavorlabel.Show()
                flavorselLDL.Show()
                flavorsel.Hide()
                tagid.Hide()
                tagidlabel.Hide()
            addsizer.Layout()
        addtype.Bind(wx.EVT_CHOICE, changechoice)
        
        addLR.SetSizer(addLRsizer)
        
        timepanel = wx.Panel(addinfo)
        timesizer = wx.BoxSizer(wx.VERTICAL)
        timesizer.Add(wx.StaticText(timepanel, label="Run Time"), 0, wx.ALIGN_CENTER_HORIZONTAL, 0)
        
        minsecpanel = wx.Panel(timepanel)
        minsecsizer = wx.BoxSizer(wx.HORIZONTAL)
        minsel = wx.SpinCtrl(minsecpanel, min=0, max=59)
        secsel = wx.SpinCtrl(minsecpanel, min=0, max=59)
        minsecsizer.Add(minsel, 0, wx.ALIGN_CENTER_VERTICAL, 0)
        minsecsizer.Add(wx.StaticText(minsecpanel, label=" : "), 0, wx.ALIGN_CENTER_VERTICAL, 0)
        minsecsizer.Add(secsel, 0, wx.ALIGN_CENTER_VERTICAL, 0)
        minsecpanel.SetSizer(minsecsizer)
        minsecpanel.Fit()
        
        timesizer.Add(minsecpanel, 0, wx.ALL | wx.ALIGN_CENTER_HORIZONTAL, 10)
        
        def add_item(event):
            minute = minsel.GetValue()
            second = secsel.GetValue()
            secs = minute*60+second
            if secs > lengths[rules["loop"]]:
                dlg = wx.MessageDialog(self, "The chosen time is outside the loop window and will not be run. Are you sure you would like to add it?", "Invalid Time", style=(wx.CENTER|wx.YES_NO|wx.NO_DEFAULT))
                resp = dlg.ShowModal()
                if resp == wx.ID_NO:
                    return
            ival = {"type": addtype.GetSelection(), "time": secs}

            if ival["type"] == 0:
                ival["flavor"] = flavorsel.GetValue().strip()
            if ival["type"] > 1:
                ival["flavor"] = flavorselLDL.GetSelection()
            
            if ival["type"] == 0:
                ival["tag"] = tagid.GetValue().strip()
    
            ix = 0
            for i, item in enumerate(rules["items"]):
                if item["time"] > secs:
                    ix = i
                    break
            else: #this is the first time i have ever had to use for-else in my life
                ix = len(rules["items"])
            rules["items"].insert(ix, ival)
            val = [actions[ival["type"]], (ival["flavor"] if isinstance(ival["flavor"], str) else ldlflavors[ival["flavor"]]) if "flavor" in ival else "", ival.get("tag", ""), str(minute)+":"+str(second).rjust(2, "0")]
            itemlist.InsertItem(ix, val[0])
            for i, col in enumerate(val[1:]):
                itemlist.SetItem(ix, i+1, col)
        
        additem = wx.Button(timepanel, label="Add")
        additem.Bind(wx.EVT_BUTTON, add_item)
        timesizer.Add(additem, 0, wx.ALIGN_CENTER_HORIZONTAL, 0)
        def del_item(event):
            sel = itemlist.GetFirstSelected()
            rules["items"].pop(sel)
            itemlist.DeleteItem(sel)
        delitem = wx.Button(timepanel, label="Delete")
        delitem.Bind(wx.EVT_BUTTON, del_item)
        timesizer.Add(delitem, 0, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP, 10)
        timepanel.SetSizer(timesizer)
        
        # exinfo = wx.Panel(addinfo)
        # exsizer = wx.BoxSizer(wx.VERTICAL)
        # Ltime = wx.SpinCtrl(exinfo, value='5', min=0, max=20)
        # def set_interval(event):
        #     rules["interval"] = Ltime.GetValue()
        # Ltime.Bind(wx.EVT_SPINCTRL, set_interval)
        # Ltime.SetValue(rules["interval"])
        # exsizer.Add(wx.StaticText(exinfo, label="Load/Run Interval"), 0, wx.ALIGN_CENTER_HORIZONTAL, 0)
        # exsizer.Add(Ltime, 0, wx.ALIGN_CENTER_HORIZONTAL, 0)
        # exinfo.SetSizer(exsizer)
        addsizer.Add(addtype, 0, wx.EXPAND | wx.ALL, 10)
        addsizer.Add(addLR, 0, wx.EXPAND | wx.ALL, 0)
        addsizer.Add(timepanel, 1, wx.EXPAND | wx.ALL, 0)
        # addsizer.Add(exinfo, 0, wx.EXPAND | wx.ALL, 10)
        addinfo.SetSizer(addsizer)
        
        uppersizer.Add(itemlist, 4, wx.EXPAND | wx.ALL)
        uppersizer.Add(addinfo, 1, wx.EXPAND | wx.ALL)
        upper.SetSizer(uppersizer)
        lower = wx.Panel(self)
        lowersizer = wx.BoxSizer(wx.HORIZONTAL)
        
        lowersizer.Add(wx.StaticText(lower, label="Cue Mode:"), 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 10)
        mode = wx.Choice(lower, choices=["RenderE", "Emulator"])
        def set_mode(event):
            rules["cuemode"] = mode.GetSelection()
        mode.Bind(wx.EVT_CHOICE, set_mode)
        mode.SetToolTip(wx.ToolTip("Choose between RenderE's cueing and cueing over SSH."))
        mode.SetSelection(rules["cuemode"])
        lowersizer.Add(mode, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 10)
        sshconf = wx.Button(lower, label="Cue Config")
        def cue_conf(event):
            global cueinfo
            dlg = CueConfigMenu(self, "Cue Config")
            resp = dlg.ShowModal()
            if resp != wx.ID_CANCEL:
                cueinfo = dlg.getcueconfig()
                with open(sshpath, "w") as f:
                    f.write(json.dumps(cueinfo))
        sshconf.SetToolTip(wx.ToolTip("Enter your renderE path or SSH parameters into this menu."))
        sshconf.Bind(wx.EVT_BUTTON, cue_conf)
        lowersizer.Add(sshconf, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 10)
        lowersizer.Add(wx.StaticText(lower, label="Loop Time:"), 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 10)
        loopsel = wx.Choice(lower, choices=["5 mins", "10 mins", "15 mins", "20 mins", "30 mins", "60 mins"])
        loopsel.SetToolTip(wx.ToolTip("The amount of time before the items in the action list repeat."))
        def change_loop(event):
            sel = loopsel.GetSelection()
            for item in rules["items"]:
                if item["time"] > lengths[sel]:
                    dlg = wx.MessageDialog(self, "Some items are outside the loop window and will not be run. Are you sure you would like to change the loop time to this?", "Confirm Action", style=(wx.CENTER|wx.YES_NO|wx.NO_DEFAULT))
                    resp = dlg.ShowModal()
                    if resp == wx.ID_YES:
                        break
                    else:
                        loopsel.SetSelection(rules["loop"])
                        return
            rules["loop"] = sel
        loopsel.Bind(wx.EVT_CHOICE, change_loop)
        loopsel.SetSelection(rules["loop"])
        startingsel = wx.Choice(lower, choices=["From current time", "From start of loop"])
        def set_startmode(event):
            rules["startmode"] = startingsel.GetSelection()
        startingsel.Bind(wx.EVT_CHOICE, set_startmode)
        startingsel.SetToolTip(wx.ToolTip("If \"From start of loop\" is selected, the actions will cue relative to when you click on \"Start\". Otherwise, the actions will cue relative to the current time."))
        startingsel.SetSelection(rules["startmode"])
        lowersizer.Add(loopsel, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 10)
        lowersizer.Add(startingsel, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 10)
        startstop = wx.Button(lower, label="Start")
        def start(event):
            global timestart
            global started
            started = not started
            startstop.SetLabel(["Start", "Stop"][started])
            if started:
                if rules["startmode"]:
                    timestart = int(time.time())
                else:
                    timestart= 0
        startstop.Bind(wx.EVT_BUTTON, start)
        def save_rules(event):
            with open(rulespath, "w") as f:
                f.write(json.dumps(rules))
        save = wx.Button(lower, label="Save")
        save.Bind(wx.EVT_BUTTON, save_rules)
        lowersizer.Add(startstop, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 10)
        lowersizer.Add(save, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 10)
        
        lower.SetSizer(lowersizer)
        
        topsizer.Add(upper, 8, wx.EXPAND | wx.ALL)
        topsizer.Add(lower, 1, wx.EXPAND | wx.ALL)
        self.SetSizer(topsizer)
        def win_destroy(event):
            global running
            running = False
        self.Bind(wx.EVT_WINDOW_DESTROY, win_destroy)


if __name__ == '__main__':
    frm = CuerFrame(None, title=f"specifiCuer", size=(850, 400))
    frm.Show()
    app.MainLoop()
