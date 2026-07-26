class OrganizationScopedQuerySetMixin:
    """
    Reusable mixin for future ViewSets (Customer, Lead, Deal, etc.) so every
    tenant only ever sees rows belonging to their own organization.
    Requires the model to have an `organization` FK.
    """

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_authenticated:
            return queryset.none()
        if user.is_superuser:
            return queryset
        return queryset.filter(organization=user.organization)

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization)