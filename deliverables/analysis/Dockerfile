FROM python:3.11.9-slim
WORKDIR /quantalytics
ENV PYTHONHASHSEED=0 PYTHONIOENCODING=utf-8 MPLBACKEND=Agg
COPY deliverables/analysis/requirements.lock /quantalytics/deliverables/analysis/requirements.lock
RUN pip install --no-cache-dir -r /quantalytics/deliverables/analysis/requirements.lock
COPY deliverables/analysis/step3_analysis.py deliverables/analysis/step4_analysis.py /quantalytics/deliverables/analysis/
COPY deliverables/evidence/inbox/ /quantalytics/deliverables/evidence/inbox/
COPY deliverables/evidence/figures/ /quantalytics/deliverables/evidence/figures/
RUN python /quantalytics/deliverables/analysis/step3_analysis.py && python /quantalytics/deliverables/analysis/step4_analysis.py --variant all
