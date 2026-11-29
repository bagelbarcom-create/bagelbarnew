from rest_framework import generics
from .models import Visitor, RequestEvent
from .serializers import VisitorSerializer, RequestEventSerializer
from apps.soc.permissions import IsSOCAdmin


class VisitorListView(generics.ListAPIView):
    queryset = Visitor.objects.all().order_by('-last_seen')
    serializer_class = VisitorSerializer
    permission_classes = [IsSOCAdmin]


class VisitorDetailView(generics.RetrieveAPIView):
    queryset = Visitor.objects.all()
    serializer_class = VisitorSerializer
    permission_classes = [IsSOCAdmin]


class RequestEventListView(generics.ListAPIView):
    serializer_class = RequestEventSerializer
    permission_classes = [IsSOCAdmin]

    def get_queryset(self):
        return RequestEvent.objects.all().order_by('-timestamp')[:200]
