from odoo import http
from odoo.http import request
from werkzeug.utils import redirect
import logging

_logger = logging.getLogger(__name__)

# Import Home to override Odoo's default /web landing page.
try:
    # path for some Odoo versions
    from odoo.addons.web.controllers.home import Home
except Exception:
    try:
        from odoo.addons.web.controllers.main import Home
    except Exception:
        Home = None


class DavaDashboardsController(http.Controller):
    @http.route('/dava_dashboards/redirect', type='http', auth='public', methods=['GET'], csrf=False)
    def redirect_dashboard(self, **kw):
        """Redirect users to the appropriate dashboard page.

        This route is `auth='public'` so clicking the Dava app will always
        reach the controller. If the user is not authenticated we send them
        to the login page with a `redirect` param that points back here.
        After successful login the same URL will be requested and the
        authenticated redirect logic will run.
        """
        # If the user is not logged in, send to login page and come back here
        if not request.session.uid:
            login_redirect = '/web/login?redirect=/dava_dashboards/redirect'
            _logger.debug('User not logged in — redirecting to login: %s', login_redirect)
            return redirect(login_redirect)

        user = request.env.user
        # Delegate to helper to determine the best redirect for this user
        target = self._determine_user_target(user)
        if not target:
            _logger.info('Redirecting user %s to default page', user.login)
            return redirect('/dava_dashboards/page/default')

        # target is either {'type': 'action', 'id': id} or {'type': 'page', 'page': name}
        try:
            if target.get('type') == 'action' and target.get('id'):
                return redirect('/web#action=%d' % (int(target['id']),))
            elif target.get('type') == 'page' and target.get('page'):
                return redirect('/dava_dashboards/page/%s' % (target['page'],))
        except Exception:
            _logger.exception('Failed to redirect to computed target, falling back to default')
        return redirect('/dava_dashboards/page/default')

    @http.route('/dava_dashboards/ping', type='http', auth='public', methods=['GET'], csrf=False)
    def ping(self, **kw):
        """Simple healthcheck to confirm controller is loaded."""
        return "OK"

    @http.route('/dava_dashboards/debug', type='http', auth='public', methods=['GET'], csrf=False)
    def debug(self, **kw):
        """Debug endpoint that shows session and group info for the current request.

        Use this to confirm whether Odoo recognizes your session and which groups
        the user belongs to.
        """
        uid = request.session.uid or 'anonymous'
        if not request.session.uid:
            return "Not logged in (session uid: %s)" % (uid,)
        user = request.env.user
        groups = []
        try:
            # list a few common groups for visibility
            for g in ['crm.group_crm_user', 'base.group_erp_manager', 'website.group_website_publisher', 'sales_team.group_sale_salesman', 'hr.group_hr_user']:
                groups.append((g, bool(user.has_group(g))))
        except Exception:
            _logger.exception('Error checking groups')
        info = 'uid=%s, login=%s, groups=%s' % (user.id, user.login, groups)
        # Also compute the redirect target so we can see where Dava will send this user
        try:
            controller = DavaDashboardsController()
            target = controller._determine_user_target(user)
            info = "%s, target=%s" % (info, repr(target))
        except Exception:
            _logger.exception('Error computing redirect target for debug output')
        return info

    @http.route('/dava_dashboards/test_target', type='http', auth='user', methods=['GET'], csrf=False)
    def test_target(self, **kw):
        """Diagnostic route for logged-in users.

        Returns a plain-text summary of the session, the user's group membership
        for relevant groups, and the computed redirect target. Use this to
        confirm that the redirect logic is correct without relying on the
        `/web` override.
        """
        try:
            import json
            user = request.env.user
            uid = request.session.uid
            env = request.env
            # Groups we commonly check
            groups_to_check = ['crm.group_crm_user', 'crm.group_crm_manager', 'sales_team.group_sale_salesman', 'sales_team.group_sale_manager', 'website.group_website_publisher', 'base.group_erp_manager', 'hr.group_hr_user']
            groups = {g: bool(user.has_group(g)) for g in groups_to_check}
            controller = DavaDashboardsController()
            target = controller._determine_user_target(user)
            payload = {
                'uid': uid,
                'login': getattr(user, 'login', None),
                'groups': groups,
                'target': target,
            }
            return request.make_response(json.dumps(payload), [('Content-Type', 'application/json')])
        except Exception:
            _logger.exception('Error in test_target')
            return request.make_response('{"error":"true"}', [('Content-Type', 'application/json')])

    @http.route('/dava_dashboards/force_login', type='http', auth='user', methods=['GET'], csrf=False)
    def force_login(self, **kw):
        """Force logout then present login page with redirect back to our controller.

        This ensures clicking the Dava app always asks for credentials even if the
        user is already authenticated.
        """
        try:
            # Redirect to Odoo logout endpoint; the redirect parameter is the
            # login URL with its own redirect back to /dava_dashboards/redirect.
            # We URL-encode the inner login redirect to ensure proper chaining.
            encoded_login = '/web/login%3Fredirect%3D%2Fdava_dashboards%2Fredirect'
            logout_url = '/web/session/logout?redirect=%s' % (encoded_login,)
            return redirect(logout_url)
        except Exception:
            _logger.exception('Error forcing logout/login')
            return redirect('/web/login?redirect=/dava_dashboards/redirect')
    def _determine_user_target(self, user):
        """Return a redirect target for the given user.

        Returns a dict with either:
          - {'type': 'action', 'id': <action id>} or
          - {'type': 'page', 'page': '<page_name>'}

        The mapping prefers real actions when the related module is installed,
        and falls back to simple dashboard pages when actions are missing.
        """
        env = request.env

        # Ordered mapping: each entry is (group_check, try_models, module_action_ref, page)
        mapping = [
            # CRM users and Sales users -> try crm.lead action, then module fallback action, then crm page
            (['crm.group_crm_user', 'crm.group_crm_manager', 'sales_team.group_sale_salesman', 'sales_team.group_sale_manager'], ['crm.lead'], 'dava_dashboards.action_dava_crm', 'crm'),
            # Website editors -> website dashboard page
            (['website.group_website_publisher', 'website.group_website_designer'], [], None, 'website'),
            # Real Estate Management custom module groups (cover both modules)
            (['real_estate_management.estate_manager', 'real_estate.group_real_estate_user'], ['estate.property', 'property.property'], None, 'real_estate'),
            # ERP Manager -> manager page
            (['base.group_erp_manager'], [], None, 'manager'),
            # HR
            (['hr.group_hr_manager', 'hr.group_hr_user'], [], None, 'hr'),
        ]

        for groups, models, action_ref, page in mapping:
            try:
                for g in groups:
                    if user.has_group(g):
                        # Try to find an existing action for provided models. Prefer
                        # actions whose name contains 'dashboard' so we land on the
                        # app dashboard instead of a generic list or form.
                        if models:
                            try:
                                Action = env['ir.actions.act_window'].sudo()
                                # First try to find a dashboard-named action for these models
                                for m in models:
                                    act = Action.search([('res_model', '=', m), ('name', 'ilike', 'dashboard')], limit=1)
                                    if act:
                                        _logger.info('Redirecting user %s to dashboard action %s (model %s)', user.login, act.id, m)
                                        return {'type': 'action', 'id': act.id}
                                # Fallback: prefer actions that include a list/kanban/tree view
                                for m in models:
                                    act = Action.search([('res_model', '=', m), ('view_mode', 'ilike', 'tree')], limit=1)
                                    if act:
                                        _logger.info('Redirecting user %s to list action %s (model %s)', user.login, act.id, m)
                                        return {'type': 'action', 'id': act.id}
                                # Last-resort: any action for the model
                                for m in models:
                                    act = Action.search([('res_model', '=', m)], limit=1)
                                    if act:
                                        _logger.info('Redirecting user %s to existing action %s (model %s)', user.login, act.id, m)
                                        return {'type': 'action', 'id': act.id}
                            except Exception:
                                _logger.exception('Error searching for actions for models %s', models)
                        # Try module-provided action by XML ID
                        if action_ref:
                            try:
                                action = env.ref(action_ref)
                                if action and getattr(action, 'id', None):
                                    return {'type': 'action', 'id': action.id}
                            except Exception:
                                _logger.debug('Action ref %s not found', action_ref)
                        # Fallback to page if defined
                        if page:
                            # Before falling back to a Dava page, try to locate
                            # an app-provided action/menu that matches the page
                            # name (for example the Website app may provide a
                            # backend dashboard action). If found, redirect to
                            # that action instead.
                            try:
                                Menu = env['ir.ui.menu'].sudo()
                                m = Menu.search([('name', 'ilike', page)], limit=1)
                                if m and getattr(m, 'action', None) and getattr(m.action, 'id', None):
                                    _logger.info('Redirecting user %s to menu action %s for page %s', user.login, m.action.id, page)
                                    return {'type': 'action', 'id': m.action.id}
                            except Exception:
                                _logger.exception('Error searching menus for page %s', page)
                            try:
                                Action = env['ir.actions.act_window'].sudo()
                                act = Action.search([('name', 'ilike', page)], limit=1)
                                if act:
                                    _logger.info('Redirecting user %s to action %s by name match for page %s', user.login, act.id, page)
                                    return {'type': 'action', 'id': act.id}
                            except Exception:
                                _logger.exception('Error searching actions for page %s', page)
                            return {'type': 'page', 'page': page}
                        break
            except Exception:
                _logger.exception('Error checking groups mapping %s', groups)

        # No special mapping found
        return None

    @http.route('/dava_dashboards/page/<string:page>', type='http', auth='user', website=True)
    def render_dashboard_page(self, page='default', **kw):
        """Render a simple QWeb template for the requested dashboard page."""
        template_map = {
            'real_estate': 'dava_dashboards.page_real_estate',
            'crm': 'dava_dashboards.page_crm',
            'sales': 'dava_dashboards.page_sales',
            'hr': 'dava_dashboards.page_hr',
            'website': 'dava_dashboards.page_website',
            'manager': 'dava_dashboards.page_manager',
            'default': 'dava_dashboards.page_default',
        }
        template = template_map.get(page, 'dava_dashboards.page_default')
        # Prepare a small set of common statistics to show on dashboards.
        # Compute what we can and fall back to 0 when models are not installed.
        stats = {
            'users_count': 0,
            'properties_count': 0,
            'offers_count': 0,
            'leads_count': 0,
            'sale_orders_count': 0,
            # action ids and fallback models for links
            'users_action': None,
            'users_model': 'res.users',
            'properties_action': None,
            'properties_model': None,
            'offers_action': None,
            'offers_model': None,
            'leads_action': None,
            'leads_model': None,
            'sale_orders_action': None,
            'sale_orders_model': None,
            # recent records (as simple lists of dicts) and quick action urls
            'users_recent': [],
            'properties_recent': [],
            'offers_recent': [],
            'leads_recent': [],
            'sale_orders_recent': [],
            'users_create_url': None,
            'properties_create_url': None,
            'offers_create_url': None,
            'leads_create_url': None,
            'sale_orders_create_url': None,
        }
        try:
            env = request.env
            def _resolve_action_for_models(model_names, fallback_refs=None):
                """Return an action id for the first matching model or fallback ref.

                `model_names` can be a list of model technical names to search for.
                `fallback_refs` can be a list of XML ids (module.record) to try via env.ref.
                Returns action id or None.
                """
                try:
                    Action = env['ir.actions.act_window'].sudo()
                    # Prefer actions that include a list/kanban/tree view mode so we land on a list.
                    preferred = None
                    for m in model_names:
                        acts = Action.search([('res_model', '=', m)])
                        for act in acts:
                            vm = (act.view_mode or '')
                            # view_mode is a comma-separated string like 'tree,form'
                            if any(x in vm for x in ('tree', 'kanban', 'list')):
                                preferred = (act.id, m)
                                break
                        if preferred:
                            return preferred
                    # Fallback: return first action found if no preferred view mode
                    for m in model_names:
                        act = Action.search([('res_model', '=', m)], limit=1)
                        if act:
                            return act.id, m
                except Exception:
                    _logger.exception('Error searching ir.actions.act_window for %s', model_names)
                if fallback_refs:
                    for ref in fallback_refs:
                        try:
                            a = env.ref(ref)
                            if a and getattr(a, 'id', None):
                                return a.id, getattr(a, 'res_model', None) or None
                        except Exception:
                            _logger.debug('Action ref %s not found', ref)
                return None, None
            try:
                # permission-aware counts: run as current user (no sudo)
                stats['users_count'] = env['res.users'].search_count([])
            except Exception:
                stats['users_count'] = 0
            # resolve action for users
            try:
                aid, amodel = _resolve_action_for_models(['res.users'], fallback_refs=['base.action_res_users'])
                stats['users_action'] = aid
                stats['users_model'] = amodel or stats['users_model']
                if aid:
                    stats['users_create_url'] = '/web#action=%s' % (aid,)
                else:
                    stats['users_create_url'] = '/web#model=%s&amp;view_type=list' % (stats['users_model'],)
            except Exception:
                _logger.exception('Error resolving users action')
            # properties: try estate.property then property.property
            try:
                props_count = 0
                if env.get('estate.property'):
                    props_count = env['estate.property'].search_count([])
                    stats['properties_model'] = 'estate.property'
                elif env.get('property.property'):
                    props_count = env['property.property'].search_count([])
                    stats['properties_model'] = 'property.property'
                else:
                    props_count = 0
                stats['properties_count'] = props_count
            except Exception:
                stats['properties_count'] = 0
            try:
                aid, amodel = _resolve_action_for_models(['estate.property', 'property.property'], fallback_refs=['real_estate.property_property_action', 'real_estate_management.action_estate_properties', 'real_estate_management.estate_property_action'])
                stats['properties_action'] = aid
                stats['properties_model'] = stats['properties_model'] or amodel
                if aid:
                    stats['properties_create_url'] = '/web#action=%s' % (aid,)
                elif stats['properties_model']:
                    stats['properties_create_url'] = '/web#model=%s&amp;view_type=list' % (stats['properties_model'],)
            except Exception:
                _logger.exception('Error resolving properties action')
            # offers: try estate.property.offer then property.offer
            try:
                offers_count = 0
                if env.get('estate.property.offer'):
                    offers_count = env['estate.property.offer'].search_count([])
                    stats['offers_model'] = 'estate.property.offer'
                elif env.get('property.offer'):
                    offers_count = env['property.offer'].search_count([])
                    stats['offers_model'] = 'property.offer'
                else:
                    offers_count = 0
                stats['offers_count'] = offers_count
            except Exception:
                stats['offers_count'] = 0
            try:
                aid, amodel = _resolve_action_for_models(['estate.property.offer', 'property.offer'])
                stats['offers_action'] = aid
                stats['offers_model'] = stats['offers_model'] or amodel
                if aid:
                    stats['offers_create_url'] = '/web#action=%s' % (aid,)
                elif stats['offers_model']:
                    stats['offers_create_url'] = '/web#model=%s&amp;view_type=list' % (stats['offers_model'],)
            except Exception:
                _logger.exception('Error resolving offers action')
            try:
                stats['leads_count'] = env['crm.lead'].search_count([])
            except Exception:
                stats['leads_count'] = 0
            try:
                aid, amodel = _resolve_action_for_models(['crm.lead'])
                stats['leads_action'] = aid
                stats['leads_model'] = amodel
                if aid:
                    stats['leads_create_url'] = '/web#action=%s' % (aid,)
                elif stats['leads_model']:
                    stats['leads_create_url'] = '/web#model=%s&amp;view_type=list' % (stats['leads_model'],)
            except Exception:
                _logger.exception('Error resolving leads action')
            try:
                stats['sale_orders_count'] = env['sale.order'].search_count([])
            except Exception:
                stats['sale_orders_count'] = 0
            try:
                aid, amodel = _resolve_action_for_models(['sale.order'])
                stats['sale_orders_action'] = aid
                stats['sale_orders_model'] = amodel
                if aid:
                    stats['sale_orders_create_url'] = '/web#action=%s' % (aid,)
                elif stats['sale_orders_model']:
                    stats['sale_orders_create_url'] = '/web#model=%s&amp;view_type=list' % (stats['sale_orders_model'],)
            except Exception:
                _logger.exception('Error resolving sale orders action')
            # Recent records: fetch a few recent records per model (permission-aware)
            try:
                if env.get('estate.property'):
                    recs = env['estate.property'].search([], order='create_date desc', limit=5)
                    stats['properties_recent'] = [{'id': r.id, 'name': r.display_name, 'url': '/web#id=%s&model=estate.property&view_type=form' % (r.id,)} for r in recs]
                elif env.get('property.property'):
                    recs = env['property.property'].search([], order='create_date desc', limit=5)
                    stats['properties_recent'] = [{'id': r.id, 'name': r.display_name, 'url': '/web#id=%s&model=property.property&view_type=form' % (r.id,)} for r in recs]
            except Exception:
                _logger.exception('Error fetching recent properties')
            try:
                if env.get('property.offer'):
                    recs = env['property.offer'].search([], order='create_date desc', limit=5)
                    stats['offers_recent'] = [{'id': r.id, 'name': r.display_name, 'url': '/web#id=%s&model=property.offer&view_type=form' % (r.id,)} for r in recs]
                elif env.get('estate.property.offer'):
                    recs = env['estate.property.offer'].search([], order='create_date desc', limit=5)
                    stats['offers_recent'] = [{'id': r.id, 'name': r.display_name, 'url': '/web#id=%s&model=estate.property.offer&view_type=form' % (r.id,)} for r in recs]
            except Exception:
                _logger.exception('Error fetching recent offers')
            try:
                if env.get('crm.lead'):
                    recs = env['crm.lead'].search([], order='create_date desc', limit=5)
                    stats['leads_recent'] = [{'id': r.id, 'name': r.display_name, 'url': '/web#id=%s&model=crm.lead&view_type=form' % (r.id,)} for r in recs]
            except Exception:
                _logger.exception('Error fetching recent leads')
            try:
                if env.get('sale.order'):
                    recs = env['sale.order'].search([], order='create_date desc', limit=5)
                    stats['sale_orders_recent'] = [{'id': r.id, 'name': r.display_name, 'url': '/web#id=%s&model=sale.order&view_type=form' % (r.id,)} for r in recs]
            except Exception:
                _logger.exception('Error fetching recent sale orders')
            try:
                recs = env['res.users'].search([], order='create_date desc', limit=5)
                stats['users_recent'] = [{'id': r.id, 'name': r.display_name, 'url': '/web#id=%s&model=res.users&view_type=form' % (r.id,)} for r in recs]
            except Exception:
                _logger.exception('Error fetching recent users')
        except Exception:
            _logger.exception('Failed to compute dashboard statistics')

        # Provide the stats to the template for rendering dynamic content.
        # For CRM page, compute user-specific metrics
        if page == 'crm':
            try:
                user = request.env.user
                # Open leads for user
                user_leads = env['crm.lead'].search([('user_id', '=', user.id), ('active', '=', True)])
                stats['user_leads_count'] = len(user_leads)
                # Pipeline value: sum expected_revenue for open leads
                pipeline = sum(lead.expected_revenue for lead in user_leads if lead.expected_revenue)
                stats['user_pipeline_value'] = pipeline
                # Overdue tasks: mail.activity where date_deadline < today and user is responsible
                from datetime import date
                today = date.today().strftime('%Y-%m-%d')
                overdue_activities = env['mail.activity'].search([('user_id', '=', user.id), ('date_deadline', '<', today)])
                stats['overdue_tasks_count'] = len(overdue_activities)
                # Meetings today: calendar.event where start_date is today and user is attendee
                meetings_today = env['calendar.event'].search([('start_date', '=', today), ('partner_ids', 'in', user.partner_id.id)])
                stats['meetings_today_count'] = len(meetings_today)
                # User's recent leads
                recs = env['crm.lead'].search([('user_id', '=', user.id)], order='create_date desc', limit=5)
                stats['leads_recent'] = [{'id': r.id, 'name': r.display_name, 'url': '/web#id=%s&model=crm.lead&view_type=form' % (r.id,)} for r in recs]
            except Exception:
                _logger.exception('Error computing user-specific CRM stats')
                stats['user_leads_count'] = 0
                stats['user_pipeline_value'] = 0.0
                stats['overdue_tasks_count'] = 0
                stats['meetings_today_count'] = 0
        return request.render(template, stats)


if Home:
    class CustomHome(Home):
        @http.route('/web', type='http', auth='none')
        def index(self, *args, **kw):
            """Override the default web client landing page.

            Behavior:
            - If the user is authenticated, redirect them to a role-specific
              dashboard page (implemented under `/dava_dashboards/page/...`).
            - If the user is not authenticated, fall back to the normal login
              / web client behaviour by calling super().index().

            Avoid infinite redirects by only redirecting when the request path
            is exactly `/web` or `/web/` (so other internal routes / anchors
            won't trigger new redirects).

            Customize the group checks below. Use `user.has_group('<module>.<xml_id>')`.
            """
            try:
                # Only trigger redirect when user already has a session
                _logger.debug('CustomHome.index called, session uid=%s, path=%s', request.session.uid, getattr(request.httprequest, 'path', None))
                if request.session.uid:
                    path = request.httprequest.path or ''
                    # Only redirect when landing exactly on /web or /web/
                    if path.rstrip('/') == '/web':
                        _logger.debug('CustomHome: user session detected, computing target')
                        # Use the actual logged in user (no sudo) so group checks
                        # and permissions reflect the real user's roles.
                        user = request.env['res.users'].browse(request.session.uid)

                        # Use centralized mapping to determine redirect
                        controller = DavaDashboardsController()
                        target = controller._determine_user_target(user)
                        _logger.debug('CustomHome: computed target=%s for user=%s', repr(target), user.login if user and getattr(user, 'login', None) else None)
                        if target:
                            try:
                                if target.get('type') == 'action' and target.get('id'):
                                    _logger.info('CustomHome: redirecting user %s to action %s', user.login, target.get('id'))
                                    return redirect('/web#action=%d' % (int(target['id']),))
                                elif target.get('type') == 'page' and target.get('page'):
                                    _logger.info('CustomHome: redirecting user %s to page %s', user.login, target.get('page'))
                                    return redirect('/dava_dashboards/page/%s' % (target['page'],))
                            except Exception:
                                _logger.exception('Failed to redirect to computed target from CustomHome')
                        # Fallback for other authenticated users
                        _logger.debug('CustomHome: no target found, redirecting to default page')
                        return redirect('/dava_dashboards/page/default')
            except Exception:
                # If anything goes wrong, fall back to normal behavior
                pass
            return super(CustomHome, self).index(*args, **kw)