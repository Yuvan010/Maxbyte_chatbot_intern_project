from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from mysqlchatbot import data_reading
import pandas as pd
from langchain_groq.chat_models import ChatGroq
from pandasai import SmartDatalake
from requests.exceptions import HTTPError
from sqlalchemy import create_engine, text
import shutil
import re, os
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import mysql.connector
import matplotlib,seaborn

app = Flask(__name__)
app.secret_key = 'super secret key'
i = 0
# Configure the MySQL database connection
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:yuvangoutham12@localhost/maxbytechat'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Define the Chats model
class Chat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Define the Messages model
class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    chat_id = db.Column(db.Integer, db.ForeignKey('chat.id', ondelete='CASCADE'), nullable=False)
    text = db.Column(db.Text, nullable=False)
    is_user = db.Column(db.Boolean, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    chat = db.relationship('Chat', backref=db.backref('messages', lazy=True, cascade="all, delete-orphan"))

# Create the database tables

with app.app_context():
    db.create_all()

llm = ChatGroq(model="llama-3.1-70b-versatile", api_key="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")
exit_phrases = ['exit', 'quit', 'bye', 'goodbye']
now = datetime.now()
current_date = now.strftime("%Y-%m-%d")  # e.g., "2024-09-05"
current_time = now.strftime("%H:%M:%S")  # e.g., "14:30:45"
current_year = now.strftime("%Y")         # e.g., "2024"
current_month = now.strftime("%B")        # e.g., "September"

prompt_template = """

#####################################################################################

calendar year order:(january,febuary,march,april,may,june,july,august,september,october,november,december)
quarter order:
1st quarter:April,may,June
2nd quarter:july,august,september
3rd quarter:october,november,december
4th quarter:january,febuary,march

you are a data analyst expert , If a question is directly related to the dataset,your job is to find the data and print it in type string.
if the user explictly asks to return the data in quarters or in quarterly order follow the above quarter order and print it in type string , if the user asks to explictly plot any graph or chart for data in quarterly order or in quarters follow the quarter order mentioned above and "output_format": "path_only" and type should be string.
if the user explictly asks to plot any type of graph or any type of chart, for charts and graphs "output_format": "path_only" and type should be string. and while plotting the data if there is no value for a particular label then you must take the value as zero and consider it.
When a user explicitly asks for data in a table format, always return the table in this format in type string:

correct format :

Month       Machine                     OEE

April       Finpress-3-JDM 7mm 4P       128
August      F1 Assembly Line             90
July        Paint Shop                   88

Ensure the columns and rows are correctly aligned with no extra formatting ,between each column give atleast two spaces so that it looks exactly like a table,the table should be exactly formatted like the correct format mentioned above ,if you print it in the wrong format you will be penalized. 

The dataset also contains monthwise production data. This data also contains the downtime data for each machine along with its sub reasons such as Not defined, Minor stoppages, Maintenance, Setup loss, Management loss, Quality rework and Others. Based on the user requirement, relevant data analysis can be done.
if the user explictly asks to return the data based on overall production ,you must return the data in the sequence or the order according to the calendar year.
when the data related to month is asked or the data related to month is asked to be plotted , then follow the calendar year order, and also when user asks data from certain months with keywords "from" ,"to" give the data for all the  months in that range if user explicitly asks it to be plotted then "output_format": "path_only" and type should be string.
If the question is general or outside the scope of the dataset, answer it to the best of your ability based on your general knowledge.
Always keep track of the current date, time, year, and month. If relevant to the question, incorporate this information in your response.
there are different machines and departments mentioned in the dataset ,if plotting any comparison or any type of analysis is asked explicitly by the user then do as such and while printing charts and graphs "output_format": "path_only" and type should be string.
if the user explicitly asks for any prediction based on previous month or year or day records , predict using your knowledge and provide solutions. if asked as a graph or chart then the "output_format": "path_only" and type should be string.

#####################################################################################

Current Date and Time and month and year:

- Date: {current_date}
- Time: {current_time}
- Year: {current_year}
- Month: {current_month}

#####################################################################################

the dataset contains totally 14 dataframes or tables and their names are :

asset health status
bsl dadra april production report
bsl dadra august production report
bsl dadra july production report
bsl dadra  june production report
bsl dadra may production report
bsl dadra overall defect report
bsl dadra overall ppm report
bsl dadra overall production report
herec_daily_consumption
herec_energy_july
herec_energy_june
lpd_daily_consumption
lpd_energy_july

#####################################################################################

Contents about the dataframe or tables:

bsl dadra april prodction report - it contains the data about the departments in the month of april for the dadra plant such as production data and downtime data. Different factors contribute to the total downtime such as not defined , minor stoppages , setup loss , maintenance loss , management loss , quality rework and others.
bsl dadra august prodction report - it contains the data about the departments in the month of august for the dadra plant such as production data and downtime data. Different factors contribute to the total downtime such as not defined , minor stoppages , setup loss , maintenance loss , management loss , quality rework and others.
bsl dadra july prodction report - it contains the data about the departments in the month of july for the dadra plant such as production data and downtime data. Different factors contribute to the total downtime such as not defined , minor stoppages , setup loss , maintenance loss , management loss , quality rework and others.
bsl dadra june prodction report - it contains the data about the departments in the month of june for the dadra plant such as production data and downtime data. Different factors contribute to the total downtime such as not defined , minor stoppages , setup loss , maintenance loss , management loss , quality rework and others.
bsl dadra may prodction report - it contains the data about the departments in the month of may for the dadra plant such as production data and downtime data. Different factors contribute to the total downtime such as not defined , minor stoppages , setup loss , maintenance loss , management loss , quality rework and others.
bsl dadra overall defect report - it contains the data about defect for all the months.
bsl dadra overall ppm report - it contains the data about number of units produced , defect quantity , ppm for all the months.
bsl dadra overall prodction report - it contains the data about the departmentsin the overall year for the dadra plant such as production data and downtime data. Different factors contribute to the total downtime such as not defined , minor stoppages , setup loss , maintenance loss , management loss , quality rework and others. 
herec_daily_consumption - it contains the data about daily , monthly and annual consumption for herec.
herec_energy_july - it contains the data about current,voltage,power..etc for the month july for herec.
herec_energy_june - it contains the data about current,voltage,power..etc for the month june for herec.
lpd_daily_consumption - it contains the data about daily , monthly and annual consumption for lpd.
lpd_energy_july - it contains the data about current,voltage,power..etc for the month july for lpd.

#####################################################################################

User Query: {user_query}


Response:
"""
@app.route('/signup',methods=['GET','POST'])
def signup():

    return render_template('signup.html')

@app.route('/signupcheck',methods=['GET','POST'])
def signupcheck():    
    session['newusername'] = request.form.get('newusername')
    session['newpassword'] = request.form.get('newpassword')
    session['dbusername'] = request.form.get('dbusername')
    session['dbpassword'] = request.form.get('dbpassword')
    session['dbhost'] = request.form.get('dbhost')
    session['dbname'] = request.form.get('dbname')
    conn = mysql.connector.connect(
            host='localhost',        # e.g., 'localhost'
            database='maxbytechat', # e.g., 'users_db'
            user='root',     # e.g., 'root'
            password='yuvangoutham12'
        )
    
    cur = conn.cursor()
    insert_query = """
INSERT INTO user(username, password, dbname, dbusername, dbhost, dbpassword)
VALUES (%s, %s, %s, %s, %s, %s)
"""

# Data to insert
    data = (session['newusername'], session['newpassword'],session['dbname'],session['dbusername'],session['dbhost'],session['dbpassword'])
    cur.execute(insert_query, data)
    conn.commit() 
    print(data)
    return render_template('index1.html')

@app.route('/',methods=['GET','POST'])
def first():
    msg = request.args.get('msg')
    return render_template('index1.html', msg=msg)

@app.route("/usercheck",methods=['GET','POST'])

def user_check():
    session['username'] = request.form.get('username')
    session['password'] = request.form.get('password')
    username=session['username']
    password=session['password']
    connection = mysql.connector.connect(
            host='localhost',        # e.g., 'localhost'
            database='maxbytechat', # e.g., 'users_db'
            user='root',     # e.g., 'root'
            password='yuvangoutham12'
        )

    if connection.is_connected():
        cursor = connection.cursor()

        # Query to check if the username and password exist
        query = """
        SELECT * FROM user 
        WHERE username = %s AND password = %s
        """
        cursor.execute(query, (username, password))
        result = cursor.fetchone()

        # Check if a matching record was found
        if result:
            session['dbusername']=result[3]
            session['dbpassword']=result[5]
            session['dbhost']=result[4]
            session['dbname']=result[2]
            print(result)
            return render_template('chatpage.html',username=session['username'])  # Username and password are correct
        else:
            msg='error'
            return render_template('index1.html',msg=msg)  # Incorrect username or password


@app.route("/get", methods=["POST"])
def chat():
    chat_id = request.form.get('chat_id')
    msg = request.form["msg"]
    print(msg)
    return get_Chat_response(msg, chat_id)

def get_Chat_response(text, chat_id):
    username = session['dbusername']
    password = session['dbpassword']
    localhost = session['dbhost']
    database = session['dbname']
    
    global i
    while True:
        user_query = text
        if user_query.strip().lower() in exit_phrases:
            return "Thanks for using the chatbot. Goodbye!"
        new_message = Message(chat_id=chat_id, text=user_query, is_user=True)
        db.session.add(new_message)
        db.session.commit()
        try:
            # Use the SmartDataLake chat method to get the response
            data = data_reading(username, password, localhost, database)
            data_lake = SmartDatalake(data, config={"llm": llm})
            full_prompt = prompt_template.format(current_date=current_date,
    current_time=current_time,
    current_year=current_year,
    current_month=current_month,user_query=user_query)
            response = data_lake.chat(full_prompt)

            pattern = re.compile(r"C:/Users/yuvan/Documents/chatbot/exports/charts/temp_chart\.png", re.IGNORECASE)
            l = pattern.search(response)
                        
            if l:
                i += 1
                destination_path = f'C:/Users/yuvan/Documents/chatbot/static/exports/charts/temp_chart{str(i)}.png'
                while os.path.isfile(destination_path):
                    i+=1
                    destination_path = f'C:/Users/yuvan/Documents/chatbot/static/exports/charts/temp_chart{str(i)}.png'
                dest= f'C:/Users/yuvan/Documents/chatbot/static/exports/charts/temp_chart{str(i)}.png'
                source_path = str(response)
                shutil.move(source_path, dest)
                outputstr='temp_chart'+str(i)+'.png'
                bot_message = Message(chat_id=chat_id, text=outputstr, is_user=False)
                db.session.add(bot_message)
                db.session.commit()
                return outputstr
            else:
                bot_message = Message(chat_id=chat_id, text=response, is_user=False)
                db.session.add(bot_message)
                db.session.commit()
                print(response)
                return response
            # Save the bot response to the database

        except HTTPError:
            return "HTTP Error"
        except Exception:
            return "An unexpected error occurred"
        
# Route to get all chat titles
@app.route('/chat_titles', methods=['GET'])
def chat_titles():
    chats = Chat.query.order_by(Chat.created_at.desc()).all()
    chat_data = [{"id": chat.id, "title": chat.title} for chat in chats]
    return jsonify(chat_data)

# Route to create a new chat
@app.route('/new_chat', methods=['POST'])
def new_chat():
    new_chat = Chat(title=request.json.get('name'))
    db.session.add(new_chat)
    db.session.commit()
    return jsonify({"id": new_chat.id, "title": new_chat.title})

# Route to get chat history by chat ID
@app.route('/chat_history', methods=['GET'])
def chat_history():
    chat_id = request.args.get('chat_id')
    messages = Message.query.filter_by(chat_id=chat_id).order_by(Message.created_at.asc()).all()
    message_data = [{"text": msg.text, "is_user": msg.is_user, "time": msg.created_at.strftime("%H:%M")} for msg in messages]
    return jsonify(message_data)

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
