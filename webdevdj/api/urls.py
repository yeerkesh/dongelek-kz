from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views
from . import admin_api
from rest_framework.routers import SimpleRouter
from .serializers import CustomTokenObtainPairSerializer

urlpatterns = [
    path('brands/', views.brand_list),
    path('messages/', views.message_list),
    path('register/', views.register_view),
    path('login/', views.LoginView.as_view(), name='token_obtain_pair'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('my-messages/', views.MyMessagesAPIView.as_view()),
    path('conversations/', views.ConversationListAPIView.as_view()),
    path('conversations/<int:car_id>/<int:user_id>/', views.ThreadAPIView.as_view()),
    path('unread-count/', views.UnreadCountAPIView.as_view()),
    path('cars-cbv/', views.CarListCreateAPIView.as_view()),
    path('cars-cbv/<int:pk>/', views.CarDetailAPIView.as_view()),
    path('cars-cbv/<int:pk>/phone/', views.CarPhoneAPIView.as_view()),
    path('my-cars/', views.MyCarsAPIView.as_view()),
    path('profile/', views.ProfileAPIView.as_view()),
    path('search/', views.SearchAPIView.as_view()),
    path('sellers/<int:pk>/', views.SellerAPIView.as_view()),
    path('assistant/', views.AssistantAPIView.as_view()),
]


# ----- admin panel API (/api/manage/..., only for staff) -----
router = SimpleRouter()
router.register('manage/brands', admin_api.AdminBrandViewSet, basename='manage-brand')
router.register('manage/cars', admin_api.AdminCarViewSet, basename='manage-car')
router.register('manage/users', admin_api.AdminUserViewSet, basename='manage-user')
router.register('manage/messages', admin_api.AdminMessageViewSet, basename='manage-message')

urlpatterns += [path('manage/stats/', admin_api.AdminStatsAPIView.as_view())]
urlpatterns += router.urls
