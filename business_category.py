"""Extract explicit business categories from imported reports."""
def get_category(report):
    for key in ('categories', 'category', 'sphere'):
        value = report.get(key)
        if isinstance(value, str): value = [value]
        if not isinstance(value, list): continue
        for item in value:
            if isinstance(item, dict): item = item.get('name')
            if isinstance(item, str):
                item = ' '.join(item.split())
                if 2 <= len(item) <= 150: return item
    return ''
