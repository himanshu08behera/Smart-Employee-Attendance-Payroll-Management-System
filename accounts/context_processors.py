from .utils import get_role


def role_info(request):
    # these values are available in every template
    role, obj=get_role(request.user)
    d={'role':role}
    if role=='company':
        d['company']=obj
        d['display_name']=obj.cname
    elif role=='employee':
        d['employee']=obj
        d['company']=obj.company
        d['display_name']=obj.name
    return d
