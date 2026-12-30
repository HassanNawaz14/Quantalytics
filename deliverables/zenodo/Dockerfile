FROM python:3.11.9-slim
WORKDIR /quantalytics
ENV PYTHONHASHSEED=0 PYTHONIOENCODING=utf-8 MPLBACKEND=Agg
COPY analysis/requirements.lock /quantalytics/analysis/requirements.lock
RUN pip install --no-cache-dir -r /quantalytics/analysis/requirements.lock
COPY analysis/step3_analysis.py analysis/step4_analysis.py /quantalytics/analysis/
COPY evidence/inbox/ /quantalytics/evidence/inbox/
COPY evidence/figures/ /quantalytics/evidence/figures/
RUN python /quantalytics/analysis/step3_analysis.py && python /quantalytics/analysis/step4_analysis.py --variant all
