# class DutyType(models.Model):
#     name = models.CharField("仕事名", max_length=50, blank=True, null=False)
#     start = models.TimeField(blank=True, null=False)
#     end = models.TimeField(blank=True, null=False)
#     same_time = models.ManyToManyField("self", verbose_name="同じ時間帯の仕事", blank=True)

#     def __str__(self):
#         return self.name
