"""
URL configuration for billing app.
"""

from django.urls import path

from core.views import exports as export_views

from . import views

urlpatterns = [
    # Unified costs view
    path('costs/', views.CostsListView.as_view(), name='costs_list'),

    # Yard costs CRUD
    path('costs/yard/add/', views.YardCostCreateView.as_view(), name='yard_cost_create'),
    path('costs/yard/<int:pk>/edit/', views.YardCostUpdateView.as_view(), name='yard_cost_update'),
    path('costs/yard/<int:pk>/delete/', views.YardCostDeleteView.as_view(), name='yard_cost_delete'),
    path('costs/yard/<int:pk>/restore/', views.yard_cost_restore, name='yard_cost_restore'),
    path('costs/yard/<int:pk>/duplicate/', views.yard_cost_duplicate, name='yard_cost_duplicate'),

    # Feed
    path('feed/', views.feed_dashboard, name='feed_dashboard'),
    path('feed-stock/add/', views.FeedStockCreateView.as_view(), name='feed_stock_create'),
    path('feed-stock/adjust/', views.feed_stock_adjust, name='feed_stock_adjust'),
    path('feed-stock/clear/', views.feed_stock_clear, name='feed_stock_clear'),
    path('feed-out/<int:location_pk>/add/', views.feed_out_create, name='feed_out_create'),
    path('feed-types/add/', views.FeedTypeCreateView.as_view(), name='feed_type_create'),
    path('feed-types/<int:pk>/edit/', views.FeedTypeUpdateView.as_view(), name='feed_type_update'),
    path('feed-types/<int:pk>/remove/', views.feed_type_remove, name='feed_type_remove'),

    # Supplier autocomplete
    path('api/suppliers/', views.supplier_autocomplete, name='supplier_autocomplete'),

    # Current owner lookup for the charge form's Bill To prefill
    path('api/horse-owner/', views.horse_owner, name='horse_owner'),

    # Extra charges
    path('charges/', views.ExtraChargeListView.as_view(), name='charge_list'),
    path('charges/add/', views.ExtraChargeCreateView.as_view(), name='charge_create'),
    path('charges/<int:pk>/edit/', views.ExtraChargeUpdateView.as_view(), name='charge_update'),
    path('charges/<int:pk>/delete/', views.ExtraChargeDeleteView.as_view(), name='charge_delete'),
    path('charges/<int:pk>/restore/', views.charge_restore, name='charge_restore'),
    path('charges/export.csv', export_views.charges_csv, name='charges_csv'),
    path('charges/margin/', views.charge_margin, name='charge_margin'),
    path('charges/requests/mine/', views.my_charge_requests, name='my_charge_requests'),
    path('charges/requests/add/', views.ChargeRequestCreateView.as_view(), name='charge_request_create'),
    path('charges/to-approve/', views.charge_approvals, name='charge_approvals'),
    path('charges/requests/<int:pk>/approve/', views.ChargeRequestApproveView.as_view(), name='charge_request_approve'),
    path('charges/requests/<int:pk>/refuse/', views.ChargeRequestRefuseView.as_view(), name='charge_request_refuse'),

    # Service providers
    path('providers/', views.ServiceProviderListView.as_view(), name='provider_list'),
    path('providers/add/', views.ServiceProviderCreateView.as_view(), name='provider_create'),
    path('providers/<int:pk>/edit/', views.ServiceProviderUpdateView.as_view(), name='provider_update'),
]
