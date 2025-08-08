import sys


def color_code(code):
    """Return ANSI color code"""
    return f'\033[0;{code}m'


def colorize(code, text):
    """Colorize text with nested color support"""
    reset_code = color_code(0)
    color = color_code(code)
    # Handle nested colors by replacing reset codes with the current color
    text = str(text).replace(reset_code, color)
    return f"{color}{text}{reset_code}"


def red(text):
    """Print text in red"""
    print(colorize('1;31', text), file=sys.stderr)


def green(text):
    """Print text in green"""
    print(colorize(32, text))


def yellow(text):
    """Print text in yellow"""
    print(colorize(33, text))


def magenta(text):
    """Return text in magenta (for inline use)"""
    return colorize(35, text)


def cyan(text):
    """Print text in cyan"""
    print(colorize(36, text))