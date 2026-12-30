import subprocess


def make_speech(data):
    subprocess.run(['pwsh.exe','-NoProfile','-NonInteractive','-Command',"""
        $ErrorActionPreference='Stop'
        Add-Type -AssemblyName System.Speech
        $speaker=[System.Speech.Synthesis.SpeechSynthesizer]::new()
        try {
            $voice=$speaker.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like 'en-*' } | Select-Object -First 1
            if (!$voice) { throw 'Install an English Windows voice for the optional speech test.' }
            $speaker.SelectVoice($voice.VoiceInfo.Name)
            $speaker.SetOutputToWaveFile((Join-Path (Get-Location) 'sample.wav'))
            $speaker.Speak('The orchard opens every Tuesday morning. Our volunteers collect fresh apples and pears in wooden baskets. Families can visit the farm and meet our friendly gardeners.')
        } finally { $speaker.Dispose() }
    """],cwd=data,check=True,timeout=45)
