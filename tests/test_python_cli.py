from hacki.cli import main


def test_info_command(capsys):
    assert main(["info"]) == 0
    output = capsys.readouterr().out
    assert "Hacki 0.2.0" in output
    assert "Python" in output


def test_help_without_command(capsys):
    assert main([]) == 0
    assert "doctor" in capsys.readouterr().out
